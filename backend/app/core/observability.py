import time
import uuid
from collections import defaultdict
from contextvars import ContextVar


request_id_ctx: ContextVar[str] = ContextVar('request_id', default='')
metrics = {
    'requests_total': 0,
    'requests_by_path': defaultdict(int),
    'errors_total': 0,
    'latency_ms_sum': 0.0,
}


def start_request(path: str) -> str:
    request_id = str(uuid.uuid4())
    request_id_ctx.set(request_id)
    metrics['requests_total'] += 1
    metrics['requests_by_path'][path] += 1
    return request_id


def finish_request(start_ts: float, is_error: bool) -> None:
    elapsed_ms = (time.perf_counter() - start_ts) * 1000.0
    metrics['latency_ms_sum'] += elapsed_ms
    if is_error:
        metrics['errors_total'] += 1


def snapshot_metrics() -> dict:
    total = metrics['requests_total']
    avg_latency = (metrics['latency_ms_sum'] / total) if total else 0.0
    return {
      'requests_total': total,
      'errors_total': metrics['errors_total'],
      'avg_latency_ms': round(avg_latency, 2),
      'requests_by_path': dict(metrics['requests_by_path']),
    }
