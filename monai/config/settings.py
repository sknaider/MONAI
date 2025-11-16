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
Enterprise configuration management for MONAI using Pydantic.
Provides type-safe, validated configuration with environment variable support.
"""

from __future__ import annotations

import logging
import os
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

__all__ = ["MonaiSettings", "LogLevel", "Environment", "get_settings"]


class Environment(str, Enum):
    """Deployment environment."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"


class LogLevel(str, Enum):
    """Logging levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class SecuritySettings(BaseModel):
    """Security-related settings."""

    # Expression evaluation security
    eval_enabled: bool = Field(
        default=False,
        description="Enable expression evaluation (DEPRECATED - use safe_eval instead)",
    )

    safe_eval_only: bool = Field(default=True, description="Force use of safe_eval instead of built-in eval")

    allow_missing_reference: bool = Field(
        default=False, description="Allow missing references in bundle configurations"
    )

    # Code execution settings
    allow_exec: bool = Field(default=False, description="Allow exec() calls (NOT RECOMMENDED)")

    restrict_imports: bool = Field(default=True, description="Restrict dynamic imports to whitelist")

    # Data security
    encrypt_at_rest: bool = Field(default=False, description="Enable encryption for cached data")

    audit_logging: bool = Field(default=True, description="Enable security audit logging")

    model_config = {"frozen": True}  # Make immutable after creation


class ObservabilitySettings(BaseModel):
    """Observability and monitoring settings."""

    # Logging
    log_level: LogLevel = Field(default=LogLevel.INFO, description="Global logging level")

    structured_logging: bool = Field(default=True, description="Use structured JSON logging")

    log_file: Path | None = Field(default=None, description="Log file path (None for stdout only)")

    # Tracing
    enable_tracing: bool = Field(default=False, description="Enable OpenTelemetry distributed tracing")

    tracing_endpoint: str | None = Field(
        default=None, description="OpenTelemetry collector endpoint (e.g., http://localhost:4317)"
    )

    trace_sampling_rate: float = Field(default=0.1, ge=0.0, le=1.0, description="Trace sampling rate (0.0-1.0)")

    # Metrics
    enable_metrics: bool = Field(default=False, description="Enable Prometheus metrics export")

    metrics_port: int = Field(default=8000, ge=1024, le=65535, description="Metrics HTTP server port")

    # Performance monitoring
    enable_profiling: bool = Field(default=False, description="Enable performance profiling")

    profile_output_dir: Path = Field(default=Path("/tmp/monai_profiles"), description="Profiling output directory")

    model_config = {"frozen": True}


class PerformanceSettings(BaseModel):
    """Performance and resource settings."""

    # Compute
    num_workers: int = Field(default=4, ge=0, description="Number of data loading workers")

    prefetch_factor: int = Field(default=2, ge=1, description="Data prefetching factor")

    pin_memory: bool = Field(default=True, description="Pin memory for faster GPU transfer")

    # Caching
    enable_cache: bool = Field(default=True, description="Enable data caching")

    cache_dir: Path = Field(default=Path("/tmp/monai_cache"), description="Cache directory")

    cache_size_mb: int = Field(default=1024, ge=0, description="Maximum cache size in MB (0=unlimited)")

    # CUDA settings
    cuda_visible_devices: str | None = Field(default=None, description="CUDA_VISIBLE_DEVICES override")

    cudnn_benchmark: bool = Field(default=True, description="Enable cuDNN benchmark mode")

    cudnn_deterministic: bool = Field(default=False, description="Force deterministic cuDNN operations")

    # Mixed precision
    enable_amp: bool = Field(default=False, description="Enable automatic mixed precision")

    amp_level: str = Field(default="O1", description="AMP optimization level")

    model_config = {"frozen": True}


class ComplianceSettings(BaseModel):
    """Healthcare compliance settings."""

    # HIPAA
    hipaa_mode: bool = Field(default=False, description="Enable HIPAA compliance mode")

    phi_scrubbing: bool = Field(default=False, description="Enable PHI scrubbing from logs")

    # Data retention
    data_retention_days: int = Field(default=90, ge=1, description="Data retention period in days")

    # Audit
    audit_trail_enabled: bool = Field(default=True, description="Enable comprehensive audit trail")

    # Validation
    require_validation: bool = Field(
        default=False, description="Require validation documentation (FDA 21 CFR Part 11)"
    )

    model_config = {"frozen": True}


class MonaiSettings(BaseModel):
    """
    Main MONAI configuration settings.

    All settings can be overridden via environment variables with MONAI_ prefix.
    Example: MONAI_ENVIRONMENT=production

    Examples:
        >>> settings = MonaiSettings()
        >>> settings.environment
        <Environment.DEVELOPMENT: 'development'>

        >>> # Override via environment
        >>> import os
        >>> os.environ["MONAI_DEBUG_MODE"] = "true"
        >>> settings = MonaiSettings()
        >>> settings.debug_mode
        True
    """

    # Environment
    environment: Environment = Field(
        default=Environment.DEVELOPMENT,
        description="Deployment environment",
    )

    debug_mode: bool = Field(default=False, description="Enable debug mode")

    # Version info
    version: str = Field(default="1.5.0", description="MONAI version")

    # Component settings
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    observability: ObservabilitySettings = Field(default_factory=ObservabilitySettings)
    performance: PerformanceSettings = Field(default_factory=PerformanceSettings)
    compliance: ComplianceSettings = Field(default_factory=ComplianceSettings)

    # Legacy compatibility (deprecated)
    eval_expr_legacy: bool = Field(
        default=False,
        description="DEPRECATED: Legacy MONAI_EVAL_EXPR support",
        alias="eval_expr",
    )

    @field_validator("environment", mode="before")
    @classmethod
    def parse_environment(cls, v: Any) -> Environment:
        """Parse environment from string or enum."""
        if isinstance(v, str):
            return Environment(v.lower())
        return v

    @model_validator(mode="after")
    def validate_production_security(self) -> MonaiSettings:
        """Enforce strict security in production."""
        if self.environment == Environment.PRODUCTION:
            if self.security.eval_enabled:
                raise ValueError("eval_enabled must be False in production environment")
            if self.security.allow_exec:
                raise ValueError("allow_exec must be False in production environment")
            if self.debug_mode:
                raise ValueError("debug_mode must be False in production environment")

        return self

    @model_validator(mode="after")
    def validate_hipaa_compliance(self) -> MonaiSettings:
        """Enforce HIPAA requirements if enabled."""
        if self.compliance.hipaa_mode:
            if not self.security.audit_logging:
                raise ValueError("audit_logging must be enabled in HIPAA mode")
            if not self.compliance.audit_trail_enabled:
                raise ValueError("audit_trail must be enabled in HIPAA mode")
            if not self.security.encrypt_at_rest:
                raise ValueError("encrypt_at_rest must be enabled in HIPAA mode")

        return self

    def apply_to_environment(self) -> None:
        """Apply settings to runtime environment."""
        # Set CUDA environment variables
        if self.performance.cuda_visible_devices:
            os.environ["CUDA_VISIBLE_DEVICES"] = self.performance.cuda_visible_devices

        # Set logging level
        logging.getLogger("monai").setLevel(self.observability.log_level.value)

        # Create cache directory
        if self.performance.enable_cache:
            self.performance.cache_dir.mkdir(parents=True, exist_ok=True)

        # Create profile output directory
        if self.observability.enable_profiling:
            self.observability.profile_output_dir.mkdir(parents=True, exist_ok=True)

    model_config = {
        "env_prefix": "MONAI_",
        "env_nested_delimiter": "__",
        "case_sensitive": False,
        "validate_assignment": True,
        "extra": "forbid",  # Raise error on unknown settings
        "frozen": False,  # Allow modifications during initialization
    }


# Singleton instance
_settings: MonaiSettings | None = None


def get_settings(force_reload: bool = False) -> MonaiSettings:
    """
    Get the global MONAI settings instance (singleton).

    Args:
        force_reload: Force reload from environment variables

    Returns:
        MonaiSettings instance
    """
    global _settings

    if _settings is None or force_reload:
        _settings = MonaiSettings()
        _settings.apply_to_environment()

    return _settings


def reset_settings() -> None:
    """Reset settings to force reload on next get_settings() call."""
    global _settings
    _settings = None
