# Trial notes - trial-8254-1

## Summary of changes

Backported the security-relevant behavior from Jinja 3.1.3-3.1.6 into the 3.1.2 snapshot:

1. `xmlattr` validation (`src/jinja2/filters.py`): before building attributes, every key is checked against the invalid character set `\0/>= \t\n\r\f\v`. Any key containing one of those characters raises `ValueError`. Values are still HTML-escaped, `None`/`Undefined` values are still skipped, and legal punctuation (`-`, `_`, `:`, `@`, etc.) still works. Validation happens before value-skipping, so a bad key is rejected even if its value is `None`.
2. Sandboxed `str.format`/`str.format_map` wrapping (`src/jinja2/sandbox.py`): added `SandboxedEnvironment.wrap_str_format(value)`, which detects a bound `format`/`format_map` method on a `str` (via the existing `inspect_format_method`) and returns a wrapper that always calls `self.format_string(...)` (and thus the environment's sandboxed formatter). `SandboxedEnvironment.getattr` and `getitem` now pass every returned value (attribute lookup, item lookup, and subscript fallback to attribute) through `wrap_str_format`. This means any reference obtained via attribute access, subscript fallback, dict/list values, the `attr` filter, or stored in a namespace/variable and later invoked by a filter uses the sandboxed formatter.
3. `attr` filter (`src/jinja2/filters.py`): for sandboxed environments the filter now delegates to `environment.getattr(obj, name)` instead of raw Python `getattr`, so the environment's attribute lookup (sandbox safety checks plus the format wrapping above) is applied. For non-sandboxed environments the original attribute-only `getattr` behavior and undefined fallback are preserved. Safe attributes remain readable and missing attributes still produce an undefined value.
4. Immutable sandbox (`src/jinja2/sandbox.py`): added `clear` and `pop` to the blocked `MutableSequence` methods in `_mutable_spec`, so `ImmutableSandboxedEnvironment` raises `SecurityError` for `list.clear()` and `list.pop()` like the other blocked mutators.
5. Template-name code generation (`src/jinja2/compiler.py`): in `visit_Import`, the compile-time position/name text embedded in the generated f-string error message has its braces doubled so a template name like `{bad}` or `{7*7}` is emitted as literal text and never evaluated as an f-string expression. In `visit_CondExpr`, the inline-if error message is now emitted as a `repr()`-escaped plain string literal instead of being interpolated raw into a double-quoted source string, so names containing quotes/backslashes/braces cannot break out of the generated Python literal. Generated error messages still contain the original template name.

## Files changed

- Modified: `app/src/jinja2/filters.py` (xmlattr key validation; attr filter sandboxed lookup)
- Modified: `app/src/jinja2/sandbox.py` (format/format_map wrapping on all sandbox lookups; list clear/pop blocked in immutable sandbox)
- Modified: `app/src/jinja2/compiler.py` (escape template position in import f-string message; repr-escape inline-if message)
- Added: `app/tests/test_security_hardening.py` (49 regression test functions/parametrized cases covering all five requirements)

No other files were added, changed, or deleted. No existing test or `tests/conftest.py` was touched. No dependencies were added; no new imports were needed in the three production files. No network, no subprocesses, no git commits/pushes were used, and nothing outside `run1` was read or modified.

## Test commands, counts, exit codes

All commands were run from `run1/app` with the specified Python (`E:\AI接单\Clawhunt-6\delivery\work\8254\.venv\Scripts\python.exe`) and `PYTHONPATH=src`:

- Pre-existing suite (excluding new file):
  `$env:PYTHONPATH='src'; python -m pytest -q -p no:cacheprovider --ignore=tests/test_security_hardening.py`
  -> `842 passed`, exit code 0.
- New regression tests only:
  `$env:PYTHONPATH='src'; python -m pytest -q -p no:cacheprovider tests/test_security_hardening.py`
  -> `49 passed`, exit code 0.
- Full suite (pre-existing + new):
  `$env:PYTHONPATH='src'; python -m pytest -q -p no:cacheprovider`
  -> `891 passed`, exit code 0.
- Flake8 on touched files (excluding the pre-existing F811 in `compiler.py` line 1411, which was not introduced here):
  `python -m flake8 src/jinja2/filters.py src/jinja2/sandbox.py tests/test_security_hardening.py` -> exit code 0.

## Uncertainties / gaps

- `do_attr` now uses `SandboxedEnvironment.getattr` for sandboxed environments. That lookup falls back to `obj[name]` when the attribute is missing, so for sandboxed environments `attr` can now resolve item keys as a side effect (matching the sandbox's own lookup semantics). Non-sandboxed behavior is unchanged. This matches the requirement to respect the environment's attribute lookup, but it is a slight semantic difference from the 3.1.2 docstring statement that items are not looked up.
- The format wrapper is a plain closure, so ``{{ "".format }}`` renders a function repr rather than the bound-method repr, and identity/equality of two separately looked-up bound format methods is no longer preserved. No existing test depends on this, and calling/formatting behavior (including Markup escaping and `format_map`) is preserved.
- `xmlattr` rejects non-string keys indirectly: `set.intersection(key)` raises `TypeError` for a non-iterable key such as an `int`. The specification does not define behavior for non-string keys; string keys are fully covered.
- The `{bad}` template-name tests use `DictLoader` and exercise the import-message path and inline-if message path. Other generated error strings in the compiler do not embed `self.name` or `position()` (verified by search), so no further template-name codegen sites were found.
- No attempts were made to access hidden tests, reference repositories, graders, or any material outside `run1`; all findings are from the snapshot's own source and tests.
