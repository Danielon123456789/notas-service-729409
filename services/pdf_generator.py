import io
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def generar_pdf(cliente: dict, folio: str, contenido: list) -> io.BytesIO:
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 750, f"Nota de Venta - Folio: {folio}")

    c.setFont("Helvetica", 12)
    c.drawString(50, 720, f"Razon Social: {cliente['razon_social']}")
    c.drawString(50, 700, f"Nombre Comercial: {cliente['nombre_comercial']}")
    c.drawString(50, 680, f"RFC: {cliente['rfc']}")
    c.drawString(50, 660, f"Correo: {cliente['correo']}")
    c.drawString(50, 640, f"Telefono: {cliente['telefono']}")

    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, 600, "Cantidad | Producto | Precio Unitario | Importe")
    c.line(50, 595, 550, 595)

    c.setFont("Helvetica", 11)
    y = 575
    for item in contenido:
        c.drawString(
            50, y,
            f"{item['cantidad']} | {item['producto']} | "
            f"${item['precio_unitario']} | ${item['importe']}"
        )
        y -= 20

    total = sum(item['importe'] for item in contenido)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y - 10, f"Total: ${total}")

    c.save()
    buffer.seek(0)
    return buffer
