import datetime
import boto3
from config import AWS_REGION, S3_BUCKET

_s3 = boto3.client('s3', region_name=AWS_REGION)


def subir_pdf(rfc: str, folio: str, pdf_buffer) -> str:
    key = f"{rfc}/{folio}.pdf"
    ahora = datetime.datetime.utcnow().isoformat()
    _s3.put_object(
        Bucket=S3_BUCKET,
        Key=key,
        Body=pdf_buffer,
        ContentType='application/pdf',
        Metadata={
            'hora-envio': ahora,
            'nota-descargada': 'false',
            'veces-enviado': '1'
        }
    )
    return key


def get_metadata(key: str) -> dict:
    obj = _s3.head_object(Bucket=S3_BUCKET, Key=key)
    return obj.get('Metadata', {})


def actualizar_metadata(key: str, metadata: dict) -> None:
    _s3.copy_object(
        Bucket=S3_BUCKET,
        CopySource={'Bucket': S3_BUCKET, 'Key': key},
        Key=key,
        MetadataDirective='REPLACE',
        ContentType='application/pdf',
        Metadata=metadata
    )


def descargar_pdf(key: str) -> bytes:
    response = _s3.get_object(Bucket=S3_BUCKET, Key=key)
    return response['Body'].read()


def marcar_descargada(key: str) -> None:
    md = get_metadata(key)
    md['nota-descargada'] = 'true'
    md.setdefault('hora-envio', datetime.datetime.utcnow().isoformat())
    md.setdefault('veces-enviado', '1')
    actualizar_metadata(key, md)


def incrementar_envio(key: str) -> int:
    md = get_metadata(key)
    veces = int(md.get('veces-enviado', '1')) + 1
    md['veces-enviado'] = str(veces)
    md['hora-envio'] = datetime.datetime.utcnow().isoformat()
    md.setdefault('nota-descargada', 'false')
    actualizar_metadata(key, md)
    return veces
