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
Enterprise Security Tests - Safe Expression Evaluation
"""

from __future__ import annotations

import unittest

import pytest

from monai.utils.safe_eval import SafeEvalError, SafeExpressionEvaluator, safe_eval


class TestSafeExpressionEvaluator(unittest.TestCase):
    """Test suite for safe expression evaluation system."""

    def setUp(self):
        """Set up test fixtures."""
        self.evaluator = SafeExpressionEvaluator()

    def test_basic_arithmetic(self):
        """Test basic arithmetic operations."""
        self.assertEqual(self.evaluator.eval("2 + 2", {}), 4)
        self.assertEqual(self.evaluator.eval("10 - 3", {}), 7)
        self.assertEqual(self.evaluator.eval("5 * 6", {}), 30)
        self.assertEqual(self.evaluator.eval("20 / 4", {}), 5.0)
        self.assertEqual(self.evaluator.eval("2 ** 8", {}), 256)

    def test_complex_expressions(self):
        """Test complex mathematical expressions."""
        result = self.evaluator.eval("(2 + 3) * 4 - 1", {})
        self.assertEqual(result, 19)

        result = self.evaluator.eval("2 ** (3 + 1)", {})
        self.assertEqual(result, 16)

    def test_variables(self):
        """Test variable substitution."""
        context = {"x": 10, "y": 20}
        result = self.evaluator.eval("x + y", context)
        self.assertEqual(result, 30)

        result = self.evaluator.eval("x * 2 + y", context)
        self.assertEqual(result, 40)

    def test_comparisons(self):
        """Test comparison operators."""
        self.assertTrue(self.evaluator.eval("5 > 3", {}))
        self.assertTrue(self.evaluator.eval("5 >= 5", {}))
        self.assertTrue(self.evaluator.eval("3 < 5", {}))
        self.assertTrue(self.evaluator.eval("5 <= 5", {}))
        self.assertTrue(self.evaluator.eval("5 == 5", {}))
        self.assertTrue(self.evaluator.eval("5 != 3", {}))

    def test_boolean_operations(self):
        """Test boolean operators."""
        self.assertTrue(self.evaluator.eval("True and True", {}))
        self.assertFalse(self.evaluator.eval("True and False", {}))
        self.assertTrue(self.evaluator.eval("True or False", {}))
        self.assertFalse(self.evaluator.eval("not True", {}))

    def test_lists_and_tuples(self):
        """Test list and tuple operations."""
        result = self.evaluator.eval("[1, 2, 3]", {})
        self.assertEqual(result, [1, 2, 3])

        result = self.evaluator.eval("(1, 2, 3)", {})
        self.assertEqual(result, (1, 2, 3))

    def test_list_comprehensions(self):
        """Test list comprehensions (safe ones)."""
        result = self.evaluator.eval("[i * 2 for i in range(5)]", {})
        self.assertEqual(result, [0, 2, 4, 6, 8])

    def test_builtin_functions(self):
        """Test allowed built-in functions."""
        self.assertEqual(self.evaluator.eval("abs(-5)", {}), 5)
        self.assertEqual(self.evaluator.eval("max([1, 5, 3])", {}), 5)
        self.assertEqual(self.evaluator.eval("min([1, 5, 3])", {}), 1)
        self.assertEqual(self.evaluator.eval("sum([1, 2, 3])", {}), 6)
        self.assertEqual(self.evaluator.eval("len([1, 2, 3])", {}), 3)


class TestSafeEvalSecurity(unittest.TestCase):
    """Security tests - ensure dangerous operations are blocked."""

    def setUp(self):
        """Set up test fixtures."""
        self.evaluator = SafeExpressionEvaluator(strict=True)

    def test_import_blocked(self):
        """Test that import statements are blocked."""
        with self.assertRaises(SafeEvalError):
            self.evaluator.eval("__import__('os')", {})

    def test_eval_blocked(self):
        """Test that eval() is not accessible."""
        with self.assertRaises(SafeEvalError):
            self.evaluator.eval("eval('2 + 2')", {})

    def test_exec_blocked(self):
        """Test that exec() is not accessible."""
        with self.assertRaises(SafeEvalError):
            self.evaluator.eval("exec('print(1)')", {})

    def test_compile_blocked(self):
        """Test that compile() is not accessible."""
        with self.assertRaises(SafeEvalError):
            self.evaluator.eval("compile('2+2', 'test', 'eval')", {})

    def test_open_blocked(self):
        """Test that file operations are blocked."""
        with self.assertRaises(SafeEvalError):
            self.evaluator.eval("open('/etc/passwd')", {})

    def test_dunder_access_blocked(self):
        """Test that access to dunder attributes is blocked."""
        with self.assertRaises(SafeEvalError):
            self.evaluator.eval("().__class__", {})

    def test_private_attribute_blocked(self):
        """Test that private attribute access is blocked."""
        context = {"obj": object()}
        with self.assertRaises(SafeEvalError):
            self.evaluator.eval("obj.__class__", context)

    @pytest.mark.security
    def test_code_injection_prevention(self):
        """Test prevention of common code injection patterns."""
        dangerous_expressions = [
            "__import__('os').system('ls')",
            "__import__('subprocess').call(['ls'])",
            "exec('import os; os.system(\"ls\")')",
            "__builtins__['eval']('2+2')",
            "().__class__.__bases__[0].__subclasses__()",
        ]

        for expr in dangerous_expressions:
            with self.assertRaises(SafeEvalError, msg=f"Failed to block: {expr}"):
                self.evaluator.eval(expr, {})

    @pytest.mark.security
    def test_resource_exhaustion_prevention(self):
        """Test prevention of resource exhaustion attacks."""
        # Very large numbers shouldn't crash
        result = self.evaluator.eval("2 ** 20", {})  # 1 million
        self.assertEqual(result, 1048576)

        # Note: We don't protect against infinite loops in comprehensions
        # This should be handled at a different layer (timeout)


class TestSafeEvalConvenience(unittest.TestCase):
    """Test the convenience safe_eval function."""

    def test_safe_eval_basic(self):
        """Test basic safe_eval usage."""
        self.assertEqual(safe_eval("2 + 2"), 4)
        self.assertEqual(safe_eval("x * 2", {"x": 10}), 20)

    def test_safe_eval_with_context(self):
        """Test safe_eval with context variables."""
        context = {"batch_size": 32, "learning_rate": 0.001}
        result = safe_eval("batch_size * 2", context)
        self.assertEqual(result, 64)

    def test_safe_eval_strict_mode(self):
        """Test strict mode enforcement."""
        with self.assertRaises(SafeEvalError):
            safe_eval("__import__('os')", strict=True)

    @pytest.mark.security
    def test_safe_eval_security(self):
        """Test safe_eval blocks dangerous operations."""
        with self.assertRaises(SafeEvalError):
            safe_eval("__import__('os').system('rm -rf /')")


class TestSafeEvalPerformance(unittest.TestCase):
    """Performance tests for safe evaluation."""

    @pytest.mark.benchmark
    def test_evaluation_performance(self):
        """Test that evaluation overhead is acceptable."""
        import time

        evaluator = SafeExpressionEvaluator()
        context = {"x": 10, "y": 20}

        # Warm up
        for _ in range(100):
            evaluator.eval("x + y", context)

        # Measure
        iterations = 10000
        start = time.perf_counter()
        for _ in range(iterations):
            evaluator.eval("x + y", context)
        duration = time.perf_counter() - start

        avg_time_us = (duration / iterations) * 1_000_000
        # Should be under 100 microseconds per eval
        self.assertLess(avg_time_us, 100, f"Average time: {avg_time_us:.2f}µs")


if __name__ == "__main__":
    unittest.main()
