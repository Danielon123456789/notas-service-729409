import threading
import queue
import time
import boto3
from config import AWS_REGION, ENVIRONMENT, CLOUDWATCH_NAMESPACE, METRICS_ENABLED

_cw = boto3.client('cloudwatch', region_name=AWS_REGION) if METRICS_ENABLED else None
_metric_queue: "queue.Queue[dict]" = queue.Queue()


def _status_range(status_code: int) -> str:
    return f"{status_code // 100}xx"


def _publish_loop():
    while True:
        try:
            metric = _metric_queue.get()
            if metric is None:
                continue
            _cw.put_metric_data(Namespace=CLOUDWATCH_NAMESPACE, MetricData=[metric])
        except Exception as e:
            print(f"[metrics] error publicando: {e}", flush=True)


if METRICS_ENABLED:
    _thread = threading.Thread(target=_publish_loop, daemon=True)
    _thread.start()


def record_request(endpoint: str, status_code: int, duration_ms: float) -> None:
    if not METRICS_ENABLED:
        return

    base_dims = [
        {"Name": "Environment", "Value": ENVIRONMENT},
        {"Name": "Endpoint",    "Value": endpoint},
    ]

    _metric_queue.put({
        "MetricName": "RequestCount",
        "Dimensions": base_dims + [{"Name": "StatusRange", "Value": _status_range(status_code)}],
        "Value": 1,
        "Unit": "Count",
    })

    _metric_queue.put({
        "MetricName": "RequestDuration",
        "Dimensions": base_dims,
        "Value": duration_ms,
        "Unit": "Milliseconds",
    })


def install_flask_middleware(app) -> None:
    from flask import g, request

    @app.before_request
    def _start_timer():
        g._start_time = time.time()

    @app.after_request
    def _record(response):
        try:
            duration_ms = (time.time() - g._start_time) * 1000.0
            endpoint = request.endpoint or request.path
            record_request(endpoint, response.status_code, duration_ms)
        except Exception as e:
            print(f"[metrics] error en after_request: {e}", flush=True)
        return response
