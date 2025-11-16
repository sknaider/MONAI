# Copyright (c) MONAI Consortium
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#     http://www.apache.org/licenses/LICENSE-2.0
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
Enterprise observability infrastructure for MONAI.
Provides structured logging, distributed tracing, and metrics collection.
"""

from __future__ import annotations

import functools
import json
import logging
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Callable, Iterator

__all__ = [
    "configure_logging",
    "get_logger",
    "StructuredLogger",
    "trace_function",
    "MetricsCollector",
    "AuditLogger",
]


class StructuredLogger:
    """
    Structured logger that outputs JSON-formatted logs for enterprise log aggregation.

    Examples:
        >>> logger = StructuredLogger("monai.training")
        >>> logger.info("training_started", epoch=1, batch_size=32)
        {"timestamp": "2024-01-15T10:30:00", "level": "INFO", "message": "training_started", ...}
    """

    def __init__(self, name: str, extra_context: dict[str, Any] | None = None):
        """
        Initialize structured logger.

        Args:
            name: Logger name (typically module name)
            extra_context: Additional context to include in all log messages
        """
        self.name = name
        self.logger = logging.getLogger(name)
        self.extra_context = extra_context or {}

    def _log(self, level: int, message: str, **kwargs: Any) -> None:
        """Internal logging method that creates structured output."""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": logging.getLevelName(level),
            "logger": self.name,
            "message": message,
            **self.extra_context,
            **kwargs,
        }

        # Convert to JSON string
        json_message = json.dumps(log_entry, default=str)
        self.logger.log(level, json_message)

    def debug(self, message: str, **kwargs: Any) -> None:
        """Log debug message with structured data."""
        self._log(logging.DEBUG, message, **kwargs)

    def info(self, message: str, **kwargs: Any) -> None:
        """Log info message with structured data."""
        self._log(logging.INFO, message, **kwargs)

    def warning(self, message: str, **kwargs: Any) -> None:
        """Log warning message with structured data."""
        self._log(logging.WARNING, message, **kwargs)

    def error(self, message: str, **kwargs: Any) -> None:
        """Log error message with structured data."""
        self._log(logging.ERROR, message, **kwargs)

    def critical(self, message: str, **kwargs: Any) -> None:
        """Log critical message with structured data."""
        self._log(logging.CRITICAL, message, **kwargs)

    def bind(self, **kwargs: Any) -> StructuredLogger:
        """
        Create a new logger with additional bound context.

        Args:
            **kwargs: Additional context to bind

        Returns:
            New StructuredLogger with merged context
        """
        new_context = {**self.extra_context, **kwargs}
        return StructuredLogger(self.name, new_context)

    @contextmanager
    def context(self, **kwargs: Any) -> Iterator[StructuredLogger]:
        """
        Context manager for temporary context binding.

        Examples:
            >>> logger = get_logger(__name__)
            >>> with logger.context(request_id="abc123") as log:
            ...     log.info("processing_request")
        """
        bound_logger = self.bind(**kwargs)
        yield bound_logger


class JSONFormatter(logging.Formatter):
    """Custom formatter for JSON-structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        # Check if message is already JSON
        try:
            json.loads(record.getMessage())
            return record.getMessage()
        except (json.JSONDecodeError, ValueError):
            # Not JSON, create structured format
            log_data = {
                "timestamp": datetime.utcnow().isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "module": record.module,
                "function": record.funcName,
                "line": record.lineno,
            }

            if record.exc_info:
                log_data["exception"] = self.formatException(record.exc_info)

            return json.dumps(log_data, default=str)


def configure_logging(
    level: str = "INFO",
    structured: bool = True,
    log_file: str | None = None,
) -> None:
    """
    Configure global logging for MONAI.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        structured: Use JSON structured logging
        log_file: Optional log file path
    """
    root_logger = logging.getLogger("monai")
    root_logger.setLevel(getattr(logging, level.upper()))

    # Remove existing handlers
    root_logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    if structured:
        console_handler.setFormatter(JSONFormatter())
    else:
        console_handler.setFormatter(
            logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        )
    root_logger.addHandler(console_handler)

    # File handler if specified
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(JSONFormatter() if structured else logging.Formatter("%(asctime)s - %(message)s"))
        root_logger.addHandler(file_handler)


def get_logger(name: str, **context: Any) -> StructuredLogger:
    """
    Get a structured logger instance.

    Args:
        name: Logger name (typically __name__)
        **context: Additional context to bind

    Returns:
        StructuredLogger instance
    """
    return StructuredLogger(name, context)


def trace_function(func: Callable | None = None, *, name: str | None = None) -> Callable:
    """
    Decorator to trace function execution with timing and logging.

    Examples:
        >>> @trace_function
        ... def train_model(epochs: int):
        ...     pass

        >>> @trace_function(name="custom_name")
        ... def process_data():
        ...     pass
    """

    def decorator(f: Callable) -> Callable:
        function_name = name or f.__name__
        logger = get_logger(f.__module__)

        @functools.wraps(f)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            start_time = time.time()
            logger.info(
                "function_started",
                function=function_name,
                args_count=len(args),
                kwargs_keys=list(kwargs.keys()),
            )

            try:
                result = f(*args, **kwargs)
                duration = time.time() - start_time

                logger.info(
                    "function_completed",
                    function=function_name,
                    duration_seconds=duration,
                    success=True,
                )

                return result

            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    "function_failed",
                    function=function_name,
                    duration_seconds=duration,
                    error=str(e),
                    error_type=type(e).__name__,
                )
                raise

        return wrapper

    if func is None:
        return decorator
    else:
        return decorator(func)


class MetricsCollector:
    """
    Simple metrics collector for performance monitoring.

    In production, this should integrate with Prometheus or similar.
    """

    def __init__(self):
        """Initialize metrics collector."""
        self.metrics: dict[str, list[float]] = {}
        self.counters: dict[str, int] = {}

    def record_value(self, name: str, value: float) -> None:
        """Record a metric value."""
        if name not in self.metrics:
            self.metrics[name] = []
        self.metrics[name].append(value)

    def increment_counter(self, name: str, amount: int = 1) -> None:
        """Increment a counter."""
        if name not in self.counters:
            self.counters[name] = 0
        self.counters[name] += amount

    @contextmanager
    def time_operation(self, name: str) -> Iterator[None]:
        """
        Context manager to time an operation.

        Examples:
            >>> collector = MetricsCollector()
            >>> with collector.time_operation("data_loading"):
            ...     # ... load data ...
            ...     pass
        """
        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            self.record_value(f"{name}_duration", duration)

    def get_summary(self) -> dict[str, Any]:
        """Get summary statistics for all metrics."""
        summary = {"counters": self.counters.copy(), "metrics": {}}

        for name, values in self.metrics.items():
            if values:
                summary["metrics"][name] = {
                    "count": len(values),
                    "min": min(values),
                    "max": max(values),
                    "mean": sum(values) / len(values),
                }

        return summary


# Global metrics collector
_metrics = MetricsCollector()


def get_metrics() -> MetricsCollector:
    """Get the global metrics collector."""
    return _metrics


class AuditLogger:
    """
    Security audit logger for compliance (HIPAA, FDA 21 CFR Part 11).

    Records all data access, modifications, and security events.
    """

    def __init__(self, logger_name: str = "monai.audit"):
        """Initialize audit logger."""
        self.logger = get_logger(logger_name)

    def log_data_access(
        self,
        user: str,
        resource: str,
        action: str,
        success: bool = True,
        **metadata: Any,
    ) -> None:
        """
        Log data access event.

        Args:
            user: User identifier
            resource: Resource being accessed
            action: Action performed (read, write, delete, etc.)
            success: Whether action succeeded
            **metadata: Additional metadata
        """
        self.logger.info(
            "data_access",
            event_type="data_access",
            user=user,
            resource=resource,
            action=action,
            success=success,
            **metadata,
        )

    def log_security_event(
        self,
        event_type: str,
        severity: str,
        description: str,
        **metadata: Any,
    ) -> None:
        """
        Log security event.

        Args:
            event_type: Type of security event
            severity: Severity level (low, medium, high, critical)
            description: Event description
            **metadata: Additional metadata
        """
        log_method = getattr(self.logger, severity.lower(), self.logger.warning)
        log_method(
            "security_event",
            event_type=event_type,
            severity=severity,
            description=description,
            **metadata,
        )

    def log_configuration_change(
        self,
        user: str,
        parameter: str,
        old_value: Any,
        new_value: Any,
        **metadata: Any,
    ) -> None:
        """
        Log configuration change for audit trail.

        Args:
            user: User making the change
            parameter: Configuration parameter
            old_value: Previous value
            new_value: New value
            **metadata: Additional metadata
        """
        self.logger.info(
            "configuration_change",
            event_type="config_change",
            user=user,
            parameter=parameter,
            old_value=str(old_value),
            new_value=str(new_value),
            **metadata,
        )


# Global audit logger
_audit_logger = AuditLogger()


def get_audit_logger() -> AuditLogger:
    """Get the global audit logger."""
    return _audit_logger
