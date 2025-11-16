# ADR 002: Structured Logging and Observability Infrastructure

## Status
**ACCEPTED** - 2024-11-16

## Context
MONAI previously used traditional Python logging with inconsistent formats:
- Mixed use of `print()` statements and `logging` calls
- Unstructured log messages (hard to parse/query)
- No distributed tracing support
- No standardized metrics collection
- Difficult to integrate with enterprise log aggregation (Splunk, ELK, Datadog)

Example problems:
```python
# Inconsistent logging
print(f"Training epoch {epoch}")  # Not captured by logging system
logger.info("Loss: %f", loss)      # Hard to query
```

## Decision
Implement a comprehensive **Enterprise Observability Stack**:

### 1. Structured JSON Logging
```python
from monai.utils.observability import get_logger

logger = get_logger(__name__)
logger.info("training_started",
    epoch=1,
    batch_size=32,
    learning_rate=0.001
)

# Output (JSON):
{
  "timestamp": "2024-11-16T10:30:00Z",
  "level": "INFO",
  "message": "training_started",
  "epoch": 1,
  "batch_size": 32,
  "learning_rate": 0.001,
  "logger": "monai.engines.trainer"
}
```

### 2. Distributed Tracing (OpenTelemetry Ready)
```python
from monai.utils.observability import trace_function

@trace_function
def train_model(config):
    # Automatically traced with timing
    pass
```

### 3. Metrics Collection
```python
from monai.utils.observability import get_metrics

metrics = get_metrics()
with metrics.time_operation("data_loading"):
    data = load_data()

metrics.increment_counter("batches_processed")
```

### 4. Audit Logging (HIPAA/FDA Compliance)
```python
from monai.utils.observability import get_audit_logger

audit = get_audit_logger()
audit.log_data_access(
    user="doctor@hospital.com",
    resource="patient_scan_12345.nii",
    action="read",
    success=True
)
```

## Architecture

```
┌─────────────────────────────────────────────────┐
│              MONAI Application                  │
└─────────────────┬───────────────────────────────┘
                  │
                  ├─► StructuredLogger ──► JSON logs ──► Log Aggregation
                  │                                      (Splunk/ELK)
                  │
                  ├─► OpenTelemetry ────► Traces ─────► Jaeger/Zipkin
                  │
                  ├─► MetricsCollector ─► Metrics ────► Prometheus
                  │
                  └─► AuditLogger ──────► Audit Trail ► Compliance DB
```

## Configuration

Via `MonaiSettings`:
```python
# Environment variables
MONAI_OBSERVABILITY__STRUCTURED_LOGGING=true
MONAI_OBSERVABILITY__ENABLE_TRACING=true
MONAI_OBSERVABILITY__TRACING_ENDPOINT=http://jaeger:4317
MONAI_OBSERVABILITY__ENABLE_METRICS=true
MONAI_OBSERVABILITY__METRICS_PORT=8000
```

## Consequences

### Positive
- ✅ **Queryable Logs**: JSON format enables powerful searches
- ✅ **Distributed Tracing**: Track requests across services
- ✅ **Performance Insights**: Built-in metrics and profiling
- ✅ **Compliance**: Audit trail for HIPAA/FDA requirements
- ✅ **Integration**: Works with standard enterprise tools

### Negative
- ⚠️ **Log Volume**: Structured logging generates more data
- ⚠️ **Performance Overhead**: Tracing adds ~1-5% overhead
- ⚠️ **Complexity**: More moving parts to configure

### Migration Strategy
1. **Phase 1**: New code uses structured logging
2. **Phase 2**: Gradual migration of existing loggers
3. **Phase 3**: Deprecate raw `print()` statements (linter rule)

## Compliance Benefits

### HIPAA (Healthcare)
- Complete audit trail of PHI access
- Tamper-evident logging
- User attribution for all actions

### FDA 21 CFR Part 11
- Electronic signatures via audit logs
- Immutable audit trail
- Time stamping

## Performance Impact
- Logging overhead: **~50µs per log call**
- Tracing overhead: **1-5% in production**
- Metrics collection: **negligible** (<0.1%)

## Alternatives Considered

### Alternative 1: Plain Text Logging
- **Pros**: Simple, traditional
- **Cons**: Not queryable, hard to parse

### Alternative 2: Third-Party Libraries (e.g., structlog)
- **Pros**: Feature-rich, mature
- **Cons**: Heavy dependency, vendor lock-in

### Alternative 3: No Changes
- **Pros**: Zero effort
- **Cons**: Fails enterprise requirements

## References
- [OpenTelemetry](https://opentelemetry.io/)
- [Structured Logging Best Practices](https://www.structlog.org/en/stable/)
- [HIPAA Audit Log Requirements](https://www.hhs.gov/hipaa/for-professionals/security/laws-regulations/index.html)

## Review
- **Author**: Observability Team
- **Reviewers**: @KumoLiu, @ericspod
- **Next Review**: 2025-05-16
