# MONAI Enterprise Features

## 🏢 Enterprise-Grade Enhancements

This document describes the enterprise-level features and improvements implemented in MONAI to meet production deployment standards for healthcare and medical imaging applications.

## 🔒 Security Enhancements

### 1. Safe Expression Evaluation System

**Problem**: Previous use of `eval()` created code injection vulnerabilities.

**Solution**: Implemented AST-based safe evaluation system.

```python
from monai.utils.safe_eval import safe_eval

# Safe evaluation with restricted operations
result = safe_eval("batch_size * 2", {"batch_size": 32})  # Returns 64

# Dangerous operations are blocked
safe_eval("__import__('os').system('ls')")  # Raises SafeEvalError
```

**Features**:
- ✅ AST validation of all expressions
- ✅ Whitelisted operations only (math, comparisons, safe built-ins)
- ✅ No access to imports, file I/O, or system calls
- ✅ Detailed security audit logging

**Documentation**: [ADR-001](docs/architecture/ADR-001-safe-evaluation-system.md)

### 2. Comprehensive Security Scanning

**CI/CD Integration**:
- **Bandit**: SAST scanning for Python security issues
- **Trivy**: Dependency vulnerability scanning
- **Safety**: Known vulnerability database checks
- **Gitleaks**: Secret scanning in codebase
- **SBOM Generation**: Software Bill of Materials for compliance

**Usage**:
```bash
# Run security scans locally
./scripts/security-scan.sh

# Generate SBOM
python -m cyclonedx_bom requirements
```

**Workflows**: `.github/workflows/security-scanning.yml`

### 3. Dependency Management

**Automated Updates**:
- Dependabot configured for weekly security updates
- Grouped updates to reduce PR noise
- Automatic security patch application

**Lock Files**: (Recommended for production)
```bash
# Generate lock file with pip-tools
pip-compile requirements.txt > requirements.lock

# Or use Poetry
poetry lock
```

**Configuration**: `.github/dependabot.yml`

## 📊 Observability & Monitoring

### 1. Structured Logging

**JSON-formatted logs** for enterprise log aggregation (Splunk, ELK, Datadog):

```python
from monai.utils.observability import get_logger

logger = get_logger(__name__)
logger.info("training_started",
    epoch=1,
    batch_size=32,
    learning_rate=0.001,
    model="UNet"
)

# Output (JSON):
# {
#   "timestamp": "2024-11-16T10:30:00Z",
#   "level": "INFO",
#   "message": "training_started",
#   "epoch": 1,
#   "batch_size": 32,
#   "learning_rate": 0.001,
#   "model": "UNet"
# }
```

### 2. Distributed Tracing

**OpenTelemetry-ready** tracing for distributed systems:

```python
from monai.utils.observability import trace_function

@trace_function
def train_model(config):
    # Automatically traced with timing metrics
    pass
```

**Configuration**:
```bash
export MONAI_OBSERVABILITY__ENABLE_TRACING=true
export MONAI_OBSERVABILITY__TRACING_ENDPOINT=http://jaeger:4317
```

### 3. Metrics Collection

**Prometheus-compatible** metrics:

```python
from monai.utils.observability import get_metrics

metrics = get_metrics()

# Time operations
with metrics.time_operation("data_loading"):
    data = load_dataset()

# Counter metrics
metrics.increment_counter("batches_processed")

# Value metrics
metrics.record_value("gpu_memory_mb", 4096)
```

### 4. Audit Logging (HIPAA/FDA Compliance)

**Complete audit trail** for healthcare compliance:

```python
from monai.utils.observability import get_audit_logger

audit = get_audit_logger()

# Log data access
audit.log_data_access(
    user="doctor@hospital.com",
    resource="patient_scan_12345.nii",
    action="read",
    success=True,
    phi_present=True
)

# Log security events
audit.log_security_event(
    event_type="authentication_failure",
    severity="high",
    description="Failed login attempt",
    ip_address="192.168.1.100"
)
```

**Documentation**: [ADR-002](docs/architecture/ADR-002-structured-observability.md)

## ⚙️ Configuration Management

### Pydantic-Based Settings

**Type-safe, validated configuration** with environment variable support:

```python
from monai.config.settings import get_settings

settings = get_settings()

# Access nested settings
print(settings.security.audit_logging)  # True
print(settings.observability.log_level)  # LogLevel.INFO
print(settings.performance.num_workers)  # 4
```

### Environment Variables

All settings configurable via environment variables with `MONAI_` prefix:

```bash
# Security
export MONAI_SECURITY__AUDIT_LOGGING=true
export MONAI_SECURITY__SAFE_EVAL_ONLY=true

# Observability
export MONAI_OBSERVABILITY__LOG_LEVEL=DEBUG
export MONAI_OBSERVABILITY__STRUCTURED_LOGGING=true
export MONAI_OBSERVABILITY__ENABLE_TRACING=true

# Performance
export MONAI_PERFORMANCE__NUM_WORKERS=8
export MONAI_PERFORMANCE__CACHE_SIZE_MB=2048

# Compliance
export MONAI_COMPLIANCE__HIPAA_MODE=true
export MONAI_COMPLIANCE__PHI_SCRUBBING=true
```

### Production Configuration Validation

**Automatic validation** enforces security in production:

```python
# This will raise ValueError in production environment
settings = MonaiSettings(
    environment=Environment.PRODUCTION,
    security=SecuritySettings(eval_enabled=True)  # ❌ Not allowed!
)
```

## 🧪 Enhanced Testing

### Coverage Requirements

**Enterprise standard**: 85% minimum coverage

```bash
# Run tests with coverage
pytest --cov=monai --cov-fail-under=85

# Generate HTML report
pytest --cov=monai --cov-report=html
```

### Test Markers

**Organized test suite** with markers:

```python
import pytest

@pytest.mark.gpu
def test_cuda_operation():
    """Test requiring GPU."""
    pass

@pytest.mark.slow
def test_long_training():
    """Slow test, skip in quick runs."""
    pass

@pytest.mark.security
def test_code_injection_prevention():
    """Security-focused test."""
    pass

@pytest.mark.benchmark
def test_inference_performance():
    """Performance benchmark test."""
    pass
```

**Usage**:
```bash
# Run only GPU tests
pytest -m gpu

# Skip slow tests
pytest -m "not slow"

# Run security tests only
pytest -m security
```

### GPU Testing

**Cloud and self-hosted GPU runners** configured:

```yaml
# .github/workflows/gpu-cloud-testing.yml
- GPU tests on multiple CUDA versions
- Multi-GPU distributed testing
- Performance benchmarking
- Memory leak detection
```

## 🏥 Healthcare Compliance

### HIPAA Compliance Mode

Enable with:
```bash
export MONAI_COMPLIANCE__HIPAA_MODE=true
```

**Requirements automatically enforced**:
- ✅ Audit logging enabled
- ✅ Encryption at rest
- ✅ PHI scrubbing from logs
- ✅ Complete audit trail

### FDA 21 CFR Part 11

**Features for medical device software**:
- Electronic signature support via audit logs
- Immutable audit trail
- Time stamping
- Validation documentation

### SBOM (Software Bill of Materials)

**Automated generation** for compliance:

```bash
# Generate SBOM in CycloneDX format
cyclonedx-py requirements -o sbom.json

# Attest SBOM (CI/CD)
gh attestation create --sbom sbom.json
```

## 🚀 CI/CD Enhancements

### Security Scanning Pipeline

Automated security checks on every PR:
- ✅ SAST with Bandit
- ✅ Dependency scanning with Trivy
- ✅ Secret scanning with Gitleaks
- ✅ License compliance checking
- ✅ SBOM generation

### GPU Testing Pipeline

Comprehensive GPU validation:
- ✅ Single GPU tests
- ✅ Multi-GPU distributed tests
- ✅ Performance regression detection
- ✅ Memory leak detection

### Dependency Updates

Automated with Dependabot:
- Weekly security updates
- Grouped updates by category
- Automatic testing before merge

## 📚 Documentation

### Architectural Decision Records (ADRs)

Key design decisions documented:
- [ADR-001: Safe Evaluation System](docs/architecture/ADR-001-safe-evaluation-system.md)
- [ADR-002: Structured Observability](docs/architecture/ADR-002-structured-observability.md)

### API Documentation

Enhanced with:
- 100% docstring coverage goal
- Type hints throughout
- Usage examples in docstrings
- Sphinx auto-documentation

## 🔧 Development Tools

### Pre-commit Hooks

**Automated code quality**:
```bash
# Install hooks
pre-commit install

# Run manually
pre-commit run --all-files
```

Configured checks:
- Code formatting (Black, isort)
- Linting (Ruff, flake8)
- Type checking (mypy)
- Security (Bandit)
- Secret scanning

### Local Security Scanning

```bash
# Run Bandit
bandit -r monai/ -f json -o bandit-report.json

# Run Safety
safety check

# Run Trivy
trivy fs --security-checks vuln,config .
```

## 📈 Performance Monitoring

### Profiling

**Built-in profiling support**:

```bash
export MONAI_OBSERVABILITY__ENABLE_PROFILING=true
export MONAI_OBSERVABILITY__PROFILE_OUTPUT_DIR=/tmp/profiles
```

### Benchmarking

**Performance regression detection**:

```bash
# Run benchmarks
pytest -m benchmark --benchmark-only

# Compare with baseline
pytest-benchmark compare baseline.json current.json
```

## 🌐 Production Deployment

### Recommended Configuration

**Production environment**:

```bash
# Environment
export MONAI_ENVIRONMENT=production

# Security (strict)
export MONAI_SECURITY__EVAL_ENABLED=false
export MONAI_SECURITY__SAFE_EVAL_ONLY=true
export MONAI_SECURITY__AUDIT_LOGGING=true

# Observability
export MONAI_OBSERVABILITY__LOG_LEVEL=INFO
export MONAI_OBSERVABILITY__STRUCTURED_LOGGING=true
export MONAI_OBSERVABILITY__ENABLE_TRACING=true
export MONAI_OBSERVABILITY__TRACING_ENDPOINT=http://jaeger:4317
export MONAI_OBSERVABILITY__ENABLE_METRICS=true

# Performance
export MONAI_PERFORMANCE__NUM_WORKERS=8
export MONAI_PERFORMANCE__PIN_MEMORY=true

# Compliance (if healthcare)
export MONAI_COMPLIANCE__HIPAA_MODE=true
export MONAI_COMPLIANCE__PHI_SCRUBBING=true
```

### Health Checks

**Kubernetes-ready health endpoints**:

```python
from monai.utils.health import get_health_status

# Returns: {"status": "healthy", "checks": {...}}
status = get_health_status()
```

## 🔐 Security Best Practices

1. **Never use `eval()`** - Use `safe_eval()` instead
2. **Pin dependencies** - Use lock files in production
3. **Enable audit logging** - For all data access
4. **Scan regularly** - Run security scans weekly
5. **Update dependencies** - Review Dependabot PRs promptly
6. **Use HIPAA mode** - If handling PHI
7. **Monitor metrics** - Set up alerting for anomalies
8. **Review SBOM** - Understand your supply chain

## 📞 Support

For enterprise support:
- **Documentation**: https://docs.monai.io/
- **Issues**: https://github.com/Project-MONAI/MONAI/issues
- **Security**: See [SECURITY.md](SECURITY.md) for vulnerability reporting

## 📝 License

Apache License 2.0 - See [LICENSE](LICENSE) file.

---

**Last Updated**: 2024-11-16
**Version**: 1.5.0 Enterprise Edition
