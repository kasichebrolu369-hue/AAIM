"""
Synthetic Logs Generator

Generates realistic application, web server, and security logs with:
- Structured logging with JSON format
- Log levels (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- Simulated errors and exceptions
- Security events
"""

import os
import time
import random
import logging
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from enum import Enum
import numpy as np
from pythonjsonlogger import jsonlogger


class LogLevel(Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogSource(Enum):
    APP = "application"
    WEB_SERVER = "web-server"
    SECURITY = "security"
    DATABASE = "database"
    CACHE = "cache"


class SyntheticLogGenerator:
    """Generates realistic synthetic logs."""
    
    def __init__(self, log_file: str = "/tmp/aaim_synthetic.log"):
        self.log_file = log_file
        self.service_names = [f"service-{i}" for i in range(5)]
        self.instance_ids = [f"instance-{i}" for i in range(3)]
        self.logger = self._setup_logger()
        
    def _setup_logger(self) -> logging.Logger:
        """Setup JSON structured logging."""
        logger = logging.getLogger("aaim-synthetic-logs")
        logger.setLevel(logging.DEBUG)
        
        # File handler with JSON formatter
        file_handler = logging.FileHandler(self.log_file)
        formatter = jsonlogger.JsonFormatter(
            '%(timestamp)s %(level)s %(service)s %(instance)s %(message)s'
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        return logger
    
    def generate_application_log(self) -> Dict:
        """Generate application logs."""
        service = random.choice(self.service_names)
        instance = random.choice(self.instance_ids)
        
        templates = [
            "Request received: {method} {path} from {client_ip}",
            "Processing request: {request_id}",
            "Request completed: {request_id} in {duration}ms with status {status}",
            "Cache hit for key: {cache_key}",
            "Database query: {query} executed in {duration}ms",
            "User {user_id} performed action {action}",
            "Background job {job_name} started",
            "Background job {job_name} completed successfully",
        ]
        
        template = random.choice(templates)
        message = template.format(
            method=random.choice(["GET", "POST", "PUT", "DELETE"]),
            path=random.choice(["/api/users", "/api/products", "/api/orders", "/health"]),
            client_ip=f"{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)}",
            request_id=f"req-{random.randint(100000, 999999)}",
            duration=random.randint(10, 5000),
            status=random.choice([200, 201, 204, 400, 401, 403, 404, 500, 502, 503]),
            cache_key=f"cache:{random.choice(['user', 'product', 'order'])}:{random.randint(1, 1000)}",
            query=f"SELECT * FROM {random.choice(['users', 'products', 'orders'])} WHERE id={random.randint(1, 1000)}",
            user_id=f"user-{random.randint(1, 10000)}",
            action=random.choice(["login", "logout", "view_profile", "update_settings", "delete_account"]),
            job_name=f"job-{random.choice(['sync', 'cleanup', 'backup', 'report', 'notification'])}"
        )
        
        level = random.choices(
            [LogLevel.DEBUG, LogLevel.INFO, LogLevel.WARNING],
            weights=[0.3, 0.6, 0.1]
        )[0]
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "level": level.value,
            "service": service,
            "instance": instance,
            "source": LogSource.APP.value,
            "message": message,
            "correlation_id": f"corr-{random.randint(100000, 999999)}"
        }
    
    def generate_web_server_log(self) -> Dict:
        """Generate web server (Nginx/Apache) logs."""
        service = random.choice(self.service_names)
        instance = random.choice(self.instance_ids)
        
        methods = ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"]
        status_codes = [200, 204, 301, 304, 400, 401, 403, 404, 429, 500, 502, 503]
        
        # Weighted distribution
        status = random.choices(
            status_codes,
            weights=[40, 5, 3, 2, 5, 3, 2, 5, 2, 15, 10, 8]
        )[0]
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "level": "INFO" if 200 <= status < 400 else "WARNING" if 400 <= status < 500 else "ERROR",
            "service": service,
            "instance": instance,
            "source": LogSource.WEB_SERVER.value,
            "message": f'{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)} - - "{random.choice(methods)} /api/v1/{random.choice(["users", "products", "orders", "payments"])} HTTP/1.1" {status} {random.randint(100, 50000)} "{random.choice(["Chrome", "Firefox", "Safari", "curl"])}"',
            "http_method": random.choice(methods),
            "status_code": status,
            "response_time_ms": random.randint(5, 5000),
            "bytes_sent": random.randint(100, 50000)
        }
    
    def generate_security_log(self) -> Dict:
        """Generate security-related logs."""
        service = random.choice(self.service_names)
        instance = random.choice(self.instance_ids)
        
        security_events = [
            "User login successful: user_id={user_id}",
            "Failed login attempt: user_id={user_id} from {ip}",
            "Unauthorized access attempt: resource={resource} user_id={user_id}",
            "API rate limit exceeded: api_key={api_key} from {ip}",
            "SQL injection attempt detected: pattern={pattern} from {ip}",
            "XSS attack attempt blocked: payload_length={length}",
            "Certificate validation failed: domain={domain}",
            "Suspicious activity: user_id={user_id} performed multiple failed attempts",
            "API key rotation: old_key={old_key} new_key={new_key}",
            "Privilege escalation attempt: user_id={user_id} from {ip}",
        ]
        
        event_template = random.choice(security_events)
        message = event_template.format(
            user_id=f"user-{random.randint(1, 10000)}",
            ip=f"{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)}",
            resource=random.choice(["/api/admin", "/api/users/profile", "/api/payments"]),
            api_key=f"key-{random.randint(100000, 999999)}",
            pattern=random.choice(["' OR '1'='1", "'; DROP TABLE users; --", "UNION SELECT"]),
            length=random.randint(50, 500),
            domain=random.choice(["example.com", "api.service.com", "auth.service.com"]),
            old_key=f"key-{random.randint(100000, 999999)}",
            new_key=f"key-{random.randint(100000, 999999)}"
        )
        
        level = random.choices(
            [LogLevel.WARNING, LogLevel.ERROR, LogLevel.CRITICAL],
            weights=[0.5, 0.3, 0.2]
        )[0]
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "level": level.value,
            "service": service,
            "instance": instance,
            "source": LogSource.SECURITY.value,
            "message": message,
            "severity": random.choice(["low", "medium", "high", "critical"]),
            "event_type": random.choice(["auth", "access_control", "injection", "rate_limit", "cert"])
        }
    
    def generate_error_log(self) -> Dict:
        """Generate error and exception logs."""
        service = random.choice(self.service_names)
        instance = random.choice(self.instance_ids)
        
        exception_types = [
            "OutOfMemoryError",
            "ConnectionTimeoutException",
            "DatabaseConnectionException",
            "APITimeoutException",
            "ValidationException",
            "AuthenticationException",
            "RuntimeException",
            "NullPointerException"
        ]
        
        exception_type = random.choice(exception_types)
        stack_trace = f"at module.function() line {random.randint(1, 500)}\nat module.caller() line {random.randint(1, 500)}"
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "level": "ERROR",
            "service": service,
            "instance": instance,
            "source": LogSource.APP.value,
            "message": f"Exception: {exception_type}: {random.choice(['Resource exhausted', 'Connection refused', 'Timeout waiting', 'Invalid input', 'Authentication failed', 'Database error'])}",
            "exception_type": exception_type,
            "stack_trace": stack_trace,
            "request_id": f"req-{random.randint(100000, 999999)}"
        }
    
    def generate_log(self, is_anomaly: bool = False) -> Dict:
        """Generate a random log entry."""
        if is_anomaly or random.random() < 0.05:
            # Generate error or security log
            if random.random() < 0.5:
                return self.generate_error_log()
            else:
                return self.generate_security_log()
        else:
            # Mix of application and web server logs
            if random.random() < 0.6:
                return self.generate_application_log()
            else:
                return self.generate_web_server_log()
    
    def run(self, interval: int = 5, logs_per_interval: int = 10, anomaly_probability: float = 0.1):
        """Start generating logs."""
        logging.info(f"Starting synthetic log generator. Writing to {self.log_file}")
        
        while True:
            try:
                for _ in range(logs_per_interval):
                    is_anomaly = random.random() < anomaly_probability
                    log_entry = self.generate_log(is_anomaly=is_anomaly)
                    
                    # Log at appropriate level
                    level = log_entry.get("level", "INFO")
                    if level == "DEBUG":
                        self.logger.debug(json.dumps(log_entry))
                    elif level == "INFO":
                        self.logger.info(json.dumps(log_entry))
                    elif level == "WARNING":
                        self.logger.warning(json.dumps(log_entry))
                    elif level == "ERROR":
                        self.logger.error(json.dumps(log_entry))
                    elif level == "CRITICAL":
                        self.logger.critical(json.dumps(log_entry))
                
                time.sleep(interval)
            except Exception as e:
                logging.error(f"Error generating logs: {e}")
                time.sleep(interval)


if __name__ == "__main__":
    generator = SyntheticLogGenerator()
    generator.run(
        interval=int(os.getenv("LOG_GENERATION_INTERVAL", 5)),
        logs_per_interval=int(os.getenv("LOGS_PER_INTERVAL", 10)),
        anomaly_probability=float(os.getenv("ANOMALY_INJECTION_PROBABILITY", 0.1))
    )
