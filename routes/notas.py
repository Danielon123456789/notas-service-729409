"""
Rutas del notas-service.

Diferencias clave vs Examen 1:
  - NO consulta tablas de clientes/productos directamente: usa HTTP a catalogos-service.
  - NO publica en SNS directamente: publica un evento en SQS y notificaciones-service envia.
  - Solo guarda IDs en su BD, sin foreign keys cross-schema.
"""
import io
from flask import Blueprint, request, jsonify, send_file

from config import get_connection, PUBLIC_BASE_URL
from services import catalogos_client
from services.catalogos_client import CatalogosError
from services.pdf_generator import generar_pdf
from services import s3_client
from services.sqs_publisher import publicar_evento_nota

notas_bp = Blueprint('notas', __name__)


def _enlace_descarga(nota_id: int) -> str:
    return f"{PUBLIC_BASE_URL}/notas/{nota_id}/descargar"


# ------------------------------------------------------------------
# POST /notas - Crear nota de venta
# ------------------------------------------------------------------
@notas_bp.route('/notas', methods=['POST'])
def crear_nota():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body JSON requerido"}), 400

    # Validacion minima de campos
    requeridos = ['folio', 'cliente_id', 'domicilio_facturacion_id',
                  'domicilio_envio_id', 'contenido']
    faltantes = [c for c in requeridos if c not in data]
    if faltantes:
        return jsonify({"error": f"Faltan campos: {faltantes}"}), 400

    # 1. Validar cliente y direcciones via catalogos-service (HTTP)
    try:
        cliente = catalogos_client.get_cliente(data['cliente_id'])
        catalogos_client.get_domicilio(data['domicilio_facturacion_id'])
        catalogos_client.get_domicilio(data['domicilio_envio_id'])
    except CatalogosError as e:
        return jsonify({"error": str(e)}), 400

    # 2. Validar productos del contenido y armar lista enriquecida para el PDF
    items_pdf = []
    try:
        for item in data['contenido']:
            producto = catalogos_client.get_producto(item['producto_id'])
            cantidad = float(item['cantidad'])
            precio_unitario = float(item['precio_unitario'])
            importe = cantidad * precio_unitario
            items_pdf.append({
                "producto": producto['nombre'],
                "cantidad": cantidad,
                "precio_unitario": precio_unitario,
                "importe": importe
            })
    except CatalogosError as e:
        return jsonify({"error": str(e)}), 400

    total = sum(i['importe'] for i in items_pdf)

    # 3. Persistir en el schema 'notas'
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO notas_venta "
            "(folio, cliente_id, domicilio_facturacion_id, domicilio_envio_id, total) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (data['folio'], data['cliente_id'],
             data['domicilio_facturacion_id'], data['domicilio_envio_id'], total)
        )
        nota_id = cursor.fetchone()[0]

        for item in data['contenido']:
            cantidad = float(item['cantidad'])
            precio_unitario = float(item['precio_unitario'])
            importe = cantidad * precio_unitario
            cursor.execute(
                "INSERT INTO contenido_nota "
                "(nota_id, producto_id, cantidad, precio_unitario, importe) "
                "VALUES (%s, %s, %s, %s, %s)",
                (nota_id, item['producto_id'], cantidad, precio_unitario, importe)
            )
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": f"Error al guardar nota: {e}"}), 500
    finally:
        cursor.close()
        conn.close()

    # 4. Generar PDF y subirlo a S3 con metadatos iniciales
    pdf_buffer = generar_pdf(cliente, data['folio'], items_pdf)
    s3_key = s3_client.subir_pdf(cliente['rfc'], data['folio'], pdf_buffer)

    # 5. Publicar evento en SQS (lo procesa notificaciones-service)
    publicar_evento_nota({
        "tipo": "NOTA_CREADA",
        "nota_id": nota_id,
        "folio": data['folio'],
        "rfc_cliente": cliente['rfc'],
        "correo_cliente": cliente['correo'],
        "s3_key": s3_key,
        "enlace_descarga": _enlace_descarga(nota_id)
    })

    return jsonify({
        "mensaje": "Nota creada",
        "id": nota_id,
        "total": total,
        "s3_key": s3_key
    }), 201


# ------------------------------------------------------------------
# GET /notas/<id> - Leer nota (NO afectar metadatos)
# ------------------------------------------------------------------
@notas_bp.route('/notas/<int:id>', methods=['GET'])
def leer_nota(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notas_venta WHERE id = %s", (id,))
    nota = cursor.fetchone()
    if not nota:
        cursor.close()
        conn.close()
        return jsonify({"error": "Nota no encontrada"}), 404

    cursor.execute(
        "SELECT producto_id, cantidad, precio_unitario, importe "
        "FROM contenido_nota WHERE nota_id = %s",
        (id,)
    )
    items = []
    for row in cursor.fetchall():
        # Para el JSON de lectura enriquecemos con el nombre del producto
        try:
            prod = catalogos_client.get_producto(row[0])
            nombre_prod = prod['nombre']
        except CatalogosError:
            nombre_prod = None
        items.append({
            "producto_id": row[0],
            "producto": nombre_prod,
            "cantidad": float(row[1]),
            "precio_unitario": float(row[2]),
            "importe": float(row[3])
        })
    cursor.close()
    conn.close()

    return jsonify({
        "id": nota[0], "folio": nota[1], "cliente_id": nota[2],
        "domicilio_facturacion_id": nota[3], "domicilio_envio_id": nota[4],
        "total": float(nota[5]),
        "contenido": items
    }), 200


# ------------------------------------------------------------------
# GET /notas/<id>/descargar - Descarga PDF + actualiza nota-descargada=true
# ------------------------------------------------------------------
@notas_bp.route('/notas/<int:id>/descargar', methods=['GET'])
def descargar_nota(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT folio, cliente_id FROM notas_venta WHERE id = %s", (id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if not row:
        return jsonify({"error": "Nota no encontrada"}), 404
    folio, cliente_id = row

    try:
        cliente = catalogos_client.get_cliente(cliente_id)
    except CatalogosError as e:
        return jsonify({"error": str(e)}), 502

    s3_key = f"{cliente['rfc']}/{folio}.pdf"

    # Marcar nota como descargada en S3
    s3_client.marcar_descargada(s3_key)

    # Descargar y devolver PDF
    pdf_data = s3_client.descargar_pdf(s3_key)
    return send_file(
        io.BytesIO(pdf_data),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f"{folio}.pdf"
    )


# ------------------------------------------------------------------
# POST /notas/<id>/reenviar - Reenvio (incrementa veces-enviado, publica SQS)
# ------------------------------------------------------------------
@notas_bp.route('/notas/<int:id>/reenviar', methods=['POST'])
def reenviar_nota(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT folio, cliente_id FROM notas_venta WHERE id = %s", (id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if not row:
        return jsonify({"error": "Nota no encontrada"}), 404
    folio, cliente_id = row

    try:
        cliente = catalogos_client.get_cliente(cliente_id)
    except CatalogosError as e:
        return jsonify({"error": str(e)}), 502

    s3_key = f"{cliente['rfc']}/{folio}.pdf"

    # Incrementar veces-enviado y actualizar hora-envio
    veces = s3_client.incrementar_envio(s3_key)

    # Publicar evento de reenvio en SQS
    publicar_evento_nota({
        "tipo": "NOTA_REENVIADA",
        "nota_id": id,
        "folio": folio,
        "rfc_cliente": cliente['rfc'],
        "correo_cliente": cliente['correo'],
        "s3_key": s3_key,
        "enlace_descarga": _enlace_descarga(id)
    })

    return jsonify({"mensaje": "Nota reenviada", "veces-enviado": veces}), 200
