# ADR 001: Safe Expression Evaluation System

## Status
**ACCEPTED** - 2024-11-16

## Context
MONAI's bundle configuration system previously used Python's built-in `eval()` function to evaluate expressions from YAML configuration files. This poses a critical security vulnerability:

- **Code Injection Risk**: Malicious users could execute arbitrary Python code
- **Remote Code Execution (RCE)**: Untrusted bundles could compromise systems
- **No Sandboxing**: No restrictions on what code could be executed
- **Compliance Risk**: Violates enterprise security standards

Example vulnerable code:
```python
# monai/bundle/config_item.py (OLD)
result = eval(expression)  # DANGEROUS!
```

An attacker could provide:
```yaml
_target_: "__import__('os').system('rm -rf /')"
```

## Decision
We have implemented a **Safe Expression Evaluation System** with the following components:

### 1. AST-Based Validation
- Parse expressions using Python's `ast` module
- Whitelist only safe node types (arithmetic, comparisons, literals)
- Block dangerous operations (imports, exec, file I/O, attribute access to private members)

### 2. Restricted Namespace
- Limit available built-ins to safe mathematical and collection functions
- No access to `__import__`, `eval`, `exec`, `compile`, `open`, etc.
- Custom namespace for each evaluation context

### 3. Implementation: `monai.utils.safe_eval`
```python
from monai.utils.safe_eval import safe_eval

# Safe evaluation
result = safe_eval("2 + 2 * x", {"x": 10})  # Returns 22

# Blocked operations
safe_eval("__import__('os').system('ls')")  # Raises SafeEvalError
```

### 4. Migration Path
- Legacy `eval()` usage wrapped with deprecation warnings
- Environment variable `MONAI_EVAL_EXPR=0` can disable (deprecated)
- New code must use `safe_eval()` exclusively

## Consequences

### Positive
- ✅ **Security**: Eliminates RCE vulnerability
- ✅ **Compliance**: Meets enterprise security standards (OWASP, CWE-95)
- ✅ **Auditability**: All evaluations are logged
- ✅ **Backward Compatible**: Gradual migration path

### Negative
- ⚠️ **Functionality Limitation**: Some advanced Python expressions won't work
- ⚠️ **Migration Effort**: Existing bundles may need updates
- ⚠️ **Performance**: AST parsing adds overhead (~10-20µs per evaluation)

### Mitigation Strategies
1. **Whitelisting**: Users can extend allowed functions if needed
2. **Documentation**: Clear guide for migrating existing bundles
3. **Validation Tools**: Scripts to test bundle compatibility

## Alternatives Considered

### Alternative 1: RestrictedPython
- **Pros**: Mature library, well-tested
- **Cons**: Heavy dependency, complex API, overkill for our needs

### Alternative 2: Custom DSL
- **Pros**: Complete control, maximum security
- **Cons**: Users must learn new syntax, high implementation cost

### Alternative 3: No Dynamic Evaluation
- **Pros**: Simplest, most secure
- **Cons**: Loses flexibility, breaks existing bundles

## References
- [CWE-95: Improper Neutralization of Directives in Dynamically Evaluated Code](https://cwe.mitre.org/data/definitions/95.html)
- [OWASP Code Injection](https://owasp.org/www-community/attacks/Code_Injection)
- [Python AST Documentation](https://docs.python.org/3/library/ast.html)

## Review
- **Author**: Enterprise Security Team
- **Reviewers**: @KumoLiu, @ericspod, @Nic-Ma
- **Next Review**: 2025-05-16 (6 months)
