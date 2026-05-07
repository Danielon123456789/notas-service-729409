import json
import boto3
from config import AWS_REGION, SQS_QUEUE_URL

_sqs = boto3.client('sqs', region_name=AWS_REGION)


def publicar_evento_nota(evento: dict) -> str:
    response = _sqs.send_message(
        QueueUrl=SQS_QUEUE_URL,
        MessageBody=json.dumps(evento)
    )
    return response['MessageId']
