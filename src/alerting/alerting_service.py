"""
Alerting Engine Service

Bridges Prometheus metrics to AAIM API by periodically querying
Prometheus for metric data and posting to the /metrics/ingest endpoint.
This enables the full alerting pipeline:
  Data Generator → Prometheus → Alerting Engine → API → Rules → Incidents
"""

import os
import time
import logging
import requests
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
PROMETHEUS_HOST = os.getenv("PROMETHEUS_HOST", "prometheus")
PROMETHEUS_PORT = os.getenv("PROMETHEUS_PORT", "9090")
API_HOST = os.getenv("API_HOST", "api")
API_PORT = os.getenv("API_PORT", "8000")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "60"))

PROMETHEUS_URL = f"http://{PROMETHEUS_HOST}:{PROMETHEUS_PORT}"
API_URL = f"http://{API_HOST}:{API_PORT}"

# Metric name mapping: rules engine name → PromQL query
METRIC_QUERIES = {
    "cpu_usage": 'cpu_usage_percent',
    "memory_usage": 'memory_usage_mb',
    "error_rate": 'error_rate_percent',
    "network_latency": 'rate(network_latency_ms_sum[5m])/rate(network_latency_ms_count[5m])',
}


def query_prometheus(query: str) -> list:
    """Query Prometheus for instant metric values."""
    try:
        resp = requests.get(
            f"{PROMETHEUS_URL}/api/v1/query",
            params={"query": query},
            timeout=10
        )
        resp.raise_for_status()
        data = resp.json()
        if data["status"] == "success":
            return data["data"]["result"]
        return []
    except Exception as e:
        logger.error(f"Prometheus query failed for '{query}': {e}")
        return []


def collect_metrics() -> list:
    """Collect all metrics from Prometheus and format for API ingestion."""
    metrics = []
    
    for rule_metric_name, prom_metric_name in METRIC_QUERIES.items():
        results = query_prometheus(prom_metric_name)
        
        for result in results:
            labels = result.get("metric", {})
            service = labels.get("service", "unknown")
            # Use exported_instance (original label) over Prometheus scrape instance
            instance = labels.get("exported_instance", labels.get("instance", "unknown"))
            value = float(result["value"][1])
            
            # Skip histogram bucket metrics (use only sum/count for latency)
            if "le" in labels:
                continue
            
            metrics.append({
                "metric_name": rule_metric_name,
                "value": value,
                "service": service,
                "instance": instance,
                "timestamp": datetime.utcnow().isoformat()
            })
    
    return metrics


def post_metrics(metrics: list) -> bool:
    """Post collected metrics to AAIM API for processing."""
    if not metrics:
        return True
    
    try:
        resp = requests.post(
            f"{API_URL}/metrics/ingest",
            json=metrics,
            timeout=120
        )
        resp.raise_for_status()
        result = resp.json()
        logger.info(f"Posted {result['metrics_count']} metrics to API")
        return True
    except Exception as e:
        logger.error(f"Failed to post metrics to API: {e}")
        return False


def wait_for_services():
    """Wait for Prometheus and API to be available."""
    logger.info("Waiting for Prometheus and API services...")
    
    for service_name, url in [("Prometheus", PROMETHEUS_URL), ("API", f"{API_URL}/health")]:
        for attempt in range(30):
            try:
                resp = requests.get(url, timeout=5)
                if resp.status_code == 200:
                    logger.info(f"{service_name} is available")
                    break
            except Exception:
                pass
            time.sleep(5)
        else:
            logger.warning(f"{service_name} not available after 150s, continuing anyway")


def run():
    """Main loop: query Prometheus, post to API."""
    logger.info("Alerting Engine Service starting...")
    logger.info(f"Prometheus: {PROMETHEUS_URL}")
    logger.info(f"API: {API_URL}")
    logger.info(f"Poll interval: {POLL_INTERVAL}s")
    
    wait_for_services()
    
    logger.info("Alerting engine running — polling metrics...")
    
    while True:
        try:
            metrics = collect_metrics()
            if metrics:
                logger.info(f"Collected {len(metrics)} metrics from Prometheus")
                post_metrics(metrics)
            else:
                logger.debug("No metrics collected this cycle")
        except Exception as e:
            logger.error(f"Error in alerting cycle: {e}")
        
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    run()
