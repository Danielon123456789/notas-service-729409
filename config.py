import os
import psycopg2

APP_PORT = int(os.environ.get("APP_PORT", "5002"))
ENVIRONMENT = os.environ.get("ENVIRONMENT", "local")

DB_CONFIG = {
    "host": os.environ["DB_HOST"],
    "database": os.environ["DB_NAME"],
    "user": os.environ["DB_USER"],
    "password": os.environ["DB_PASSWORD"],
    "port": int(os.environ.get("DB_PORT", "5432")),
    "sslmode": os.environ.get("DB_SSLMODE", "require"),
    "options": "-c search_path=notas,public"
}


def get_connection():
    return psycopg2.connect(**DB_CONFIG)


CATALOGOS_URL = os.environ["CATALOGOS_URL"].rstrip("/")

AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
S3_BUCKET = os.environ["S3_BUCKET"]
SQS_QUEUE_URL = os.environ["SQS_QUEUE_URL"]

PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", f"http://localhost:{APP_PORT}")

CLOUDWATCH_NAMESPACE = os.environ.get("CLOUDWATCH_NAMESPACE", "Examen2/NotasService")
METRICS_ENABLED = os.environ.get("METRICS_ENABLED", "true").lower() == "true"
