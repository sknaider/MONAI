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
Enterprise Configuration Tests
"""

from __future__ import annotations

import os
import unittest
from pathlib import Path

import pytest

from monai.config.settings import (
    ComplianceSettings,
    Environment,
    LogLevel,
    MonaiSettings,
    ObservabilitySettings,
    PerformanceSettings,
    SecuritySettings,
    get_settings,
    reset_settings,
)


class TestSecuritySettings(unittest.TestCase):
    """Test security settings."""

    def test_default_security_settings(self):
        """Test default security settings are secure."""
        settings = SecuritySettings()

        self.assertFalse(settings.eval_enabled, "eval should be disabled by default")
        self.assertTrue(settings.safe_eval_only, "safe_eval should be enforced")
        self.assertFalse(settings.allow_exec, "exec should be disabled")
        self.assertTrue(settings.restrict_imports, "imports should be restricted")
        self.assertTrue(settings.audit_logging, "audit logging should be enabled")

    def test_security_settings_immutable(self):
        """Test that security settings are immutable after creation."""
        settings = SecuritySettings()

        with self.assertRaises((AttributeError, ValueError)):
            settings.eval_enabled = True


class TestMonaiSettings(unittest.TestCase):
    """Test main MONAI settings."""

    def setUp(self):
        """Set up test environment."""
        # Clear any existing settings
        reset_settings()

        # Clear environment variables
        for key in list(os.environ.keys()):
            if key.startswith("MONAI_"):
                del os.environ[key]

    def tearDown(self):
        """Clean up after tests."""
        reset_settings()

    def test_default_settings(self):
        """Test default settings values."""
        settings = MonaiSettings()

        self.assertEqual(settings.environment, Environment.DEVELOPMENT)
        self.assertFalse(settings.debug_mode)
        self.assertEqual(settings.version, "1.5.0")

    def test_environment_from_env_var(self):
        """Test loading environment from environment variable."""
        os.environ["MONAI_ENVIRONMENT"] = "production"
        settings = MonaiSettings()

        self.assertEqual(settings.environment, Environment.PRODUCTION)

    def test_nested_settings_from_env_var(self):
        """Test loading nested settings from environment variables."""
        os.environ["MONAI_SECURITY__EVAL_ENABLED"] = "true"
        os.environ["MONAI_OBSERVABILITY__LOG_LEVEL"] = "DEBUG"

        settings = MonaiSettings()

        self.assertTrue(settings.security.eval_enabled)
        self.assertEqual(settings.observability.log_level, LogLevel.DEBUG)

    def test_production_security_validation(self):
        """Test that production enforces strict security."""
        with self.assertRaises(ValueError):
            MonaiSettings(
                environment=Environment.PRODUCTION,
                security=SecuritySettings(eval_enabled=True),
            )

        with self.assertRaises(ValueError):
            MonaiSettings(
                environment=Environment.PRODUCTION,
                security=SecuritySettings(allow_exec=True),
            )

        with self.assertRaises(ValueError):
            MonaiSettings(environment=Environment.PRODUCTION, debug_mode=True)

    def test_hipaa_compliance_validation(self):
        """Test HIPAA compliance requirements."""
        with self.assertRaises(ValueError):
            MonaiSettings(
                compliance=ComplianceSettings(hipaa_mode=True),
                security=SecuritySettings(audit_logging=False),
            )

        with self.assertRaises(ValueError):
            MonaiSettings(
                compliance=ComplianceSettings(
                    hipaa_mode=True,
                    audit_trail_enabled=False,
                )
            )

    def test_valid_production_config(self):
        """Test a valid production configuration."""
        settings = MonaiSettings(
            environment=Environment.PRODUCTION,
            debug_mode=False,
            security=SecuritySettings(
                eval_enabled=False,
                allow_exec=False,
                audit_logging=True,
            ),
            observability=ObservabilitySettings(
                log_level=LogLevel.INFO,
                structured_logging=True,
            ),
        )

        self.assertEqual(settings.environment, Environment.PRODUCTION)
        self.assertFalse(settings.security.eval_enabled)

    def test_settings_singleton(self):
        """Test that get_settings returns a singleton."""
        settings1 = get_settings()
        settings2 = get_settings()

        self.assertIs(settings1, settings2, "Should return the same instance")

    def test_settings_reload(self):
        """Test forcing a settings reload."""
        settings1 = get_settings()

        os.environ["MONAI_DEBUG_MODE"] = "true"
        settings2 = get_settings(force_reload=True)

        self.assertIsNot(settings1, settings2)
        self.assertTrue(settings2.debug_mode)


class TestObservabilitySettings(unittest.TestCase):
    """Test observability settings."""

    def test_default_observability_settings(self):
        """Test default observability settings."""
        settings = ObservabilitySettings()

        self.assertEqual(settings.log_level, LogLevel.INFO)
        self.assertTrue(settings.structured_logging)
        self.assertFalse(settings.enable_tracing)
        self.assertFalse(settings.enable_metrics)

    def test_trace_sampling_rate_validation(self):
        """Test trace sampling rate is between 0 and 1."""
        # Valid rates
        ObservabilitySettings(trace_sampling_rate=0.0)
        ObservabilitySettings(trace_sampling_rate=0.5)
        ObservabilitySettings(trace_sampling_rate=1.0)

        # Invalid rates
        with self.assertRaises(ValueError):
            ObservabilitySettings(trace_sampling_rate=-0.1)

        with self.assertRaises(ValueError):
            ObservabilitySettings(trace_sampling_rate=1.5)

    def test_metrics_port_validation(self):
        """Test metrics port validation."""
        # Valid ports
        ObservabilitySettings(metrics_port=8000)
        ObservabilitySettings(metrics_port=9090)

        # Invalid ports (below 1024 - requires root)
        with self.assertRaises(ValueError):
            ObservabilitySettings(metrics_port=80)

        # Invalid ports (above 65535)
        with self.assertRaises(ValueError):
            ObservabilitySettings(metrics_port=70000)


class TestPerformanceSettings(unittest.TestCase):
    """Test performance settings."""

    def test_default_performance_settings(self):
        """Test default performance settings."""
        settings = PerformanceSettings()

        self.assertEqual(settings.num_workers, 4)
        self.assertEqual(settings.prefetch_factor, 2)
        self.assertTrue(settings.pin_memory)
        self.assertTrue(settings.enable_cache)

    def test_cache_directory_creation(self):
        """Test cache directory can be configured."""
        temp_cache = Path("/tmp/test_monai_cache")
        settings = PerformanceSettings(cache_dir=temp_cache)

        self.assertEqual(settings.cache_dir, temp_cache)


class TestComplianceSettings(unittest.TestCase):
    """Test compliance settings."""

    def test_default_compliance_settings(self):
        """Test default compliance settings."""
        settings = ComplianceSettings()

        self.assertFalse(settings.hipaa_mode)
        self.assertFalse(settings.phi_scrubbing)
        self.assertTrue(settings.audit_trail_enabled)
        self.assertEqual(settings.data_retention_days, 90)

    def test_data_retention_validation(self):
        """Test data retention must be positive."""
        # Valid
        ComplianceSettings(data_retention_days=30)

        # Invalid
        with self.assertRaises(ValueError):
            ComplianceSettings(data_retention_days=0)

        with self.assertRaises(ValueError):
            ComplianceSettings(data_retention_days=-1)


@pytest.mark.integration
class TestSettingsIntegration(unittest.TestCase):
    """Integration tests for settings system."""

    def setUp(self):
        """Set up test environment."""
        reset_settings()

        for key in list(os.environ.keys()):
            if key.startswith("MONAI_"):
                del os.environ[key]

    def tearDown(self):
        """Clean up."""
        reset_settings()

    def test_full_production_environment(self):
        """Test complete production environment configuration."""
        # Set environment variables
        os.environ["MONAI_ENVIRONMENT"] = "production"
        os.environ["MONAI_SECURITY__AUDIT_LOGGING"] = "true"
        os.environ["MONAI_OBSERVABILITY__LOG_LEVEL"] = "WARNING"
        os.environ["MONAI_OBSERVABILITY__STRUCTURED_LOGGING"] = "true"
        os.environ["MONAI_PERFORMANCE__NUM_WORKERS"] = "8"

        settings = get_settings(force_reload=True)

        self.assertEqual(settings.environment, Environment.PRODUCTION)
        self.assertTrue(settings.security.audit_logging)
        self.assertEqual(settings.observability.log_level, LogLevel.WARNING)
        self.assertTrue(settings.observability.structured_logging)
        self.assertEqual(settings.performance.num_workers, 8)

    def test_hipaa_production_environment(self):
        """Test HIPAA-compliant production configuration."""
        os.environ["MONAI_ENVIRONMENT"] = "production"
        os.environ["MONAI_COMPLIANCE__HIPAA_MODE"] = "true"
        os.environ["MONAI_SECURITY__ENCRYPT_AT_REST"] = "true"
        os.environ["MONAI_SECURITY__AUDIT_LOGGING"] = "true"
        os.environ["MONAI_COMPLIANCE__AUDIT_TRAIL_ENABLED"] = "true"
        os.environ["MONAI_COMPLIANCE__PHI_SCRUBBING"] = "true"

        settings = get_settings(force_reload=True)

        self.assertTrue(settings.compliance.hipaa_mode)
        self.assertTrue(settings.security.encrypt_at_rest)
        self.assertTrue(settings.compliance.phi_scrubbing)


if __name__ == "__main__":
    unittest.main()
