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
Safe expression evaluation system for MONAI.
Replaces dangerous eval() calls with a sandboxed, AST-validated approach.
"""

from __future__ import annotations

import ast
import operator
import warnings
from typing import Any

__all__ = ["SafeExpressionEvaluator", "safe_eval", "SafeEvalError"]


class SafeEvalError(Exception):
    """Raised when an expression contains forbidden operations."""

    pass


class SafeExpressionEvaluator(ast.NodeVisitor):
    """
    AST-based safe expression evaluator that only allows whitelisted operations.

    This prevents code injection attacks by validating the AST before evaluation.
    Only mathematical operations, comparisons, and safe built-ins are allowed.

    Examples:
        >>> evaluator = SafeExpressionEvaluator()
        >>> evaluator.eval("2 + 2 * 3", {})
        8
        >>> evaluator.eval("x + y", {"x": 10, "y": 20})
        30
        >>> evaluator.eval("import os", {})  # doctest: +SKIP
        SafeEvalError: Forbidden node type: Import
    """

    # Whitelisted AST node types
    ALLOWED_NODES = {
        ast.Expression,
        ast.Constant,  # Python 3.8+
        ast.Num,  # Backward compatibility
        ast.Str,  # Backward compatibility
        ast.NameConstant,  # Backward compatibility
        ast.Name,
        ast.Load,
        ast.BinOp,
        ast.UnaryOp,
        ast.Compare,
        ast.BoolOp,
        ast.IfExp,
        ast.List,
        ast.Tuple,
        ast.Dict,
        ast.Subscript,
        ast.Index,
        ast.Slice,
        ast.Attribute,
        ast.Call,
        ast.Lambda,
        ast.ListComp,
        ast.comprehension,
        ast.GeneratorExp,
    }

    # Whitelisted operators
    ALLOWED_OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.LShift: operator.lshift,
        ast.RShift: operator.rshift,
        ast.BitOr: operator.or_,
        ast.BitXor: operator.xor,
        ast.BitAnd: operator.and_,
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
        ast.Not: operator.not_,
        ast.Invert: operator.invert,
    }

    # Whitelisted comparison operators
    ALLOWED_COMPARISONS = {
        ast.Eq: operator.eq,
        ast.NotEq: operator.ne,
        ast.Lt: operator.lt,
        ast.LtE: operator.le,
        ast.Gt: operator.gt,
        ast.GtE: operator.ge,
        ast.Is: operator.is_,
        ast.IsNot: operator.is_not,
        ast.In: lambda x, y: x in y,
        ast.NotIn: lambda x, y: x not in y,
    }

    # Whitelisted boolean operators
    ALLOWED_BOOL_OPS = {ast.And: lambda x, y: x and y, ast.Or: lambda x, y: x or y}

    # Whitelisted built-in functions
    ALLOWED_BUILTINS = {
        "abs": abs,
        "all": all,
        "any": any,
        "bool": bool,
        "dict": dict,
        "enumerate": enumerate,
        "filter": filter,
        "float": float,
        "int": int,
        "len": len,
        "list": list,
        "map": map,
        "max": max,
        "min": min,
        "range": range,
        "reversed": reversed,
        "round": round,
        "sorted": sorted,
        "str": str,
        "sum": sum,
        "tuple": tuple,
        "zip": zip,
    }

    def __init__(self, allowed_names: dict[str, Any] | None = None, strict: bool = True):
        """
        Initialize the safe evaluator.

        Args:
            allowed_names: Dictionary of allowed variable names and their values
            strict: If True, raise errors on forbidden operations. If False, warn only.
        """
        self.allowed_names = allowed_names or {}
        self.strict = strict
        self.forbidden_nodes: list[str] = []

    def visit(self, node: ast.AST) -> None:
        """Visit an AST node and validate it."""
        node_type = type(node)

        if node_type not in self.ALLOWED_NODES:
            error_msg = f"Forbidden node type: {node_type.__name__}"
            self.forbidden_nodes.append(error_msg)

            if self.strict:
                raise SafeEvalError(error_msg)
            else:
                warnings.warn(f"Potentially unsafe operation: {error_msg}", SecurityWarning, stacklevel=2)

        # Check for forbidden attribute access
        if isinstance(node, ast.Attribute):
            # Block access to dangerous attributes like __class__, __import__, etc.
            if node.attr.startswith("_"):
                error_msg = f"Access to private/dunder attributes forbidden: {node.attr}"
                if self.strict:
                    raise SafeEvalError(error_msg)
                else:
                    warnings.warn(error_msg, SecurityWarning, stacklevel=2)

        # Recursively validate all child nodes
        self.generic_visit(node)

    def eval(self, expression: str, context: dict[str, Any] | None = None) -> Any:
        """
        Safely evaluate an expression string.

        Args:
            expression: String expression to evaluate
            context: Dictionary of allowed variables

        Returns:
            Result of the expression evaluation

        Raises:
            SafeEvalError: If the expression contains forbidden operations
            SyntaxError: If the expression has invalid syntax
        """
        if context is None:
            context = {}

        # Combine allowed names with context
        safe_context = {**self.allowed_names, **context}

        try:
            # Parse the expression into an AST
            tree = ast.parse(expression, mode="eval")
        except SyntaxError as e:
            raise SyntaxError(f"Invalid expression syntax: {e}") from e

        # Validate the AST
        self.visit(tree)

        # Create a safe namespace with only allowed builtins
        safe_namespace = {"__builtins__": self.ALLOWED_BUILTINS.copy()}
        safe_namespace.update(safe_context)

        try:
            # Compile and evaluate with restricted namespace
            code = compile(tree, "<safe_eval>", "eval")
            result = eval(code, safe_namespace)
            return result
        except Exception as e:
            raise SafeEvalError(f"Error evaluating expression: {e}") from e


def safe_eval(expression: str, context: dict[str, Any] | None = None, strict: bool = True) -> Any:
    """
    Convenience function for safe expression evaluation.

    This is a drop-in replacement for Python's built-in eval() that prevents
    code injection attacks by restricting allowed operations.

    Args:
        expression: String expression to evaluate
        context: Dictionary of allowed variables
        strict: If True, raise errors on forbidden operations

    Returns:
        Result of the expression evaluation

    Examples:
        >>> safe_eval("2 + 2")
        4
        >>> safe_eval("x * 2", {"x": 10})
        20
        >>> safe_eval("[i**2 for i in range(5)]")
        [0, 1, 4, 9, 16]
    """
    evaluator = SafeExpressionEvaluator(strict=strict)
    return evaluator.eval(expression, context)


# Provide a compatibility layer for existing code
def eval_with_deprecation_warning(*args: Any, **kwargs: Any) -> Any:
    """
    Deprecated: Use safe_eval instead.

    This function will be removed in a future version.
    """
    warnings.warn(
        "Using unsafe eval() is deprecated. Please migrate to safe_eval().",
        DeprecationWarning,
        stacklevel=2,
    )
    return safe_eval(*args, **kwargs)
