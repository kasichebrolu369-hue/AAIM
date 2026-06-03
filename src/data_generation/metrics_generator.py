"""
Synthetic Metrics Generator

Generates realistic metrics for multiple services and instances including:
- CPU usage
- Memory usage
- Network latency
- Error rates
- Request rates
- Disk I/O
"""

import os
import time
import random
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import numpy as np
from prometheus_client import CollectorRegistry, Gauge, Histogram, Counter, start_http_server


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MetricsGenerator:
    """Generates synthetic metrics with realistic patterns and anomalies."""
    
    def __init__(self, num_services: int = 5, num_instances: int = 3):
        self.num_services = num_services
        self.num_instances = num_instances
        self.registry = CollectorRegistry()
        self.metrics = self._initialize_metrics()
        self.service_names = [f"service-{i}" for i in range(num_services)]
        self.instance_ids = [f"instance-{i}" for i in range(num_instances)]
        
    def _initialize_metrics(self) -> Dict:
        """Initialize Prometheus metrics."""
        metrics = {
            'cpu_usage': Gauge(
                'cpu_usage_percent',
                'CPU usage percentage',
                ['service', 'instance'],
                registry=self.registry
            ),
            'memory_usage': Gauge(
                'memory_usage_mb',
                'Memory usage in MB',
                ['service', 'instance'],
                registry=self.registry
            ),
            'network_latency': Histogram(
                'network_latency_ms',
                'Network latency in milliseconds',
                ['service', 'instance'],
                buckets=(10, 50, 100, 250, 500, 1000),
                registry=self.registry
            ),
            'error_rate': Gauge(
                'error_rate_percent',
                'Error rate percentage',
                ['service', 'instance'],
                registry=self.registry
            ),
            'request_rate': Gauge(
                'request_rate_per_sec',
                'Request rate per second',
                ['service', 'instance'],
                registry=self.registry
            ),
            'disk_io': Gauge(
                'disk_io_mbps',
                'Disk I/O in MB/s',
                ['service', 'instance'],
                registry=self.registry
            ),
            'exception_count': Counter(
                'exceptions_total',
                'Total number of exceptions',
                ['service', 'instance', 'exception_type'],
                registry=self.registry
            ),
        }
        return metrics
    
    def generate_cpu_metric(self, is_anomaly: bool = False) -> float:
        """Generate CPU usage with normal distribution, optionally with spike."""
        base_cpu = np.random.normal(loc=40, scale=15)
        base_cpu = np.clip(base_cpu, 5, 95)
        
        if is_anomaly:
            # CPU spike anomaly
            base_cpu = np.random.uniform(85, 99)
        
        return float(base_cpu)
    
    def generate_memory_metric(self, is_anomaly: bool = False) -> float:
        """Generate memory usage with potential memory leak pattern."""
        base_memory = np.random.normal(loc=2048, scale=512)
        base_memory = np.clip(base_memory, 512, 8192)
        
        if is_anomaly:
            # Memory leak pattern
            base_memory = np.random.uniform(6000, 8000)
        
        return float(base_memory)
    
    def generate_latency_metric(self, is_anomaly: bool = False) -> float:
        """Generate network latency with occasional spikes."""
        base_latency = np.random.exponential(scale=50)
        base_latency = np.clip(base_latency, 5, 1000)
        
        if is_anomaly:
            # Latency spike
            base_latency = np.random.uniform(800, 2000)
        
        return float(base_latency)
    
    def generate_error_rate_metric(self, is_anomaly: bool = False) -> float:
        """Generate error rate, can simulate cascading failures."""
        base_error_rate = np.random.beta(a=2, b=95) * 5
        base_error_rate = np.clip(base_error_rate, 0.01, 10)
        
        if is_anomaly:
            # Error spike
            base_error_rate = np.random.uniform(15, 50)
        
        return float(base_error_rate)
    
    def generate_request_rate_metric(self) -> float:
        """Generate request rate with diurnal pattern."""
        hour = datetime.now().hour
        base_rate = 500 if 6 <= hour <= 22 else 100
        request_rate = base_rate + np.random.normal(0, 50)
        request_rate = np.clip(request_rate, 50, 2000)
        
        return float(request_rate)
    
    def generate_disk_io_metric(self, is_anomaly: bool = False) -> float:
        """Generate disk I/O metrics."""
        base_io = np.random.exponential(scale=30)
        base_io = np.clip(base_io, 5, 500)
        
        if is_anomaly:
            base_io = np.random.uniform(300, 600)
        
        return float(base_io)
    
    def update_metrics(self, anomaly_probability: float = 0.1):
        """Update all metrics with simulated data."""
        for service in self.service_names:
            for instance in self.instance_ids:
                # Determine if this service instance has an anomaly
                is_anomaly = random.random() < anomaly_probability
                
                # Update metrics
                cpu_val = self.generate_cpu_metric(is_anomaly=is_anomaly)
                mem_val = self.generate_memory_metric(is_anomaly=is_anomaly)
                latency_val = self.generate_latency_metric(is_anomaly=is_anomaly)
                error_val = self.generate_error_rate_metric(is_anomaly=is_anomaly)
                req_val = self.generate_request_rate_metric()
                disk_val = self.generate_disk_io_metric(is_anomaly=is_anomaly)
                
                self.metrics['cpu_usage'].labels(service=service, instance=instance).set(cpu_val)
                self.metrics['memory_usage'].labels(service=service, instance=instance).set(mem_val)
                self.metrics['network_latency'].labels(service=service, instance=instance).observe(latency_val)
                self.metrics['error_rate'].labels(service=service, instance=instance).set(error_val)
                self.metrics['request_rate'].labels(service=service, instance=instance).set(req_val)
                self.metrics['disk_io'].labels(service=service, instance=instance).set(disk_val)
                
                # Random exception tracking
                if is_anomaly or random.random() < 0.05:
                    exception_types = ['OutOfMemory', 'ConnectionTimeout', 'DatabaseError', 'APIError']
                    exc_type = random.choice(exception_types)
                    self.metrics['exception_count'].labels(
                        service=service,
                        instance=instance,
                        exception_type=exc_type
                    ).inc()
    
    def run(self, interval: int = 60, metrics_port: int = 8001):
        """Start the metrics generator service."""
        logger.info(f"Starting Prometheus metrics exporter on port {metrics_port}")
        start_http_server(metrics_port, registry=self.registry)
        
        logger.info("Metrics generator started. Generating synthetic data...")
        while True:
            try:
                self.update_metrics()
                logger.debug(f"Metrics updated at {datetime.now()}")
                time.sleep(interval)
            except Exception as e:
                logger.error(f"Error updating metrics: {e}")
                time.sleep(interval)


if __name__ == "__main__":
    generator = MetricsGenerator(
        num_services=int(os.getenv("NUM_SERVICES", 5)),
        num_instances=int(os.getenv("NUM_INSTANCES_PER_SERVICE", 3))
    )
    
    # Generate metrics every 60 seconds
    generator.run(
        interval=int(os.getenv("SYNTHETIC_DATA_GENERATION_INTERVAL", 60)),
        metrics_port=int(os.getenv("METRICS_PORT", 8001))
    )
