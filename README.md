# notas-service

API REST para el manejo de notas de venta. Consulta datos de clientes y productos
vía HTTP a `catalogos-service`. Genera PDFs, los sube a S3 y publica eventos
en SQS para que `notificaciones-service` envíe el correo.

## Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/notas` | Crear nota (genera PDF, sube a S3, publica SQS) |
| GET | `/notas/{id}` | Leer nota (no afecta metadatos S3) |
| GET | `/notas/{id}/descargar` | Descargar PDF (marca `nota-descargada=true`) |
| POST | `/notas/{id}/reenviar` | Reenviar correo (incrementa `veces-enviado`) |

## Variables de entorno

Ver `.env.example`.

## Ejecución local

```bash
cp .env.example .env
pip install -r requirements.txt
python app.py
```

