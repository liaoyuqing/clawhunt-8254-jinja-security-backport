# TRIAL_NOTES — Jinja 3.1.2 security backport (run2)

## Scope

Worked only inside `E:\AI接单\Clawhunt-6\delivery\work\8254\trial\run2`. No files outside that
directory were read, listed, or searched (except the explicitly provided Python
interpreter at `..\.venv\Scripts\python.exe`). No network search/fetch or API calls were
made. No git commit or push was performed. Temporary probe/red-check copies were created
inside run2 and deleted before finishing.

## Files changed

Production (only the three allowed files):

- `app/src/jinja2/filters.py`
  - Added `from inspect import getattr_static` (stdlib).
  - `xmlattr`: added `_attr_key_re = re.compile(r"[\s/>=]", flags=re.ASCII)`; rejects keys
    containing ASCII whitespace or `/`, `>`, `=` with `ValueError`. Values are still escaped;
    `None`/`Undefined` values are still skipped; safe punctuation (`-`, `_`, `:`, `@`) works.
  - `attr` filter: uses `getattr_static` to check attribute existence, then delegates to
    `environment.getattr(obj, name)` so sandbox checks, custom `getattr` overrides, and
    string-format wrapping all apply. Missing attributes still yield `environment.undefined`;
    item lookup fallback is still avoided.
- `app/src/jinja2/sandbox.py`
  - Added `SandboxedEnvironment.wrap_str_format`, which replaces a bound `str.format` /
    `str.format_map` method with a small closure that routes calls through
    `self.format_string(...)` (so the sandboxed formatter is always used).
  - `getattr` and `getitem` now apply `wrap_str_format` on every success path (attribute
    lookup, subscript lookup, and subscript's attribute fallback). This covers attribute
    access, the `attr` filter (via `environment.getattr`), subscript fallback, mapping item
    storage, and namespace storage before values reach filters.
  - Added `clear` and `pop` to the `abc.MutableSequence` blocklist used by
    `modifies_known_mutable`, so `ImmutableSandboxedEnvironment` rejects `list.clear()` and
    `list.pop()`.
- `app/src/jinja2/compiler.py`
  - `CodeGenerator.position` now escapes `{` and `}` (doubles them) before the position is
    embedded in generated f-string error messages, preventing template names from injecting
    f-string expressions into generated Python.

Tests (new file only; no existing test functions or `conftest.py` were modified):

- `app/tests/test_security_backport.py` — 46 new regression tests covering:
  - xmlattr dangerous key characters (space, tab, LF, CR, FF, VT, `/`, `>`, `=`), invalid key
    with a skipped value, safe punctuation, non-ASCII whitespace, value escaping and
    `None`/`Undefined` skipping.
  - sandboxed `str.format` obtained via attribute access, `attr` filter, subscript fallback,
    mapping item, namespace storage, and `format_map` via attribute/namespace, including
    invocation from a filter that calls the value directly; direct formatting and Markup
    escaping still work.
  - `attr` filter: safe attributes readable, missing attributes undefined, no item fallback,
    sandbox checks applied, custom `Environment.getattr` honored (blocked and custom result).
  - `ImmutableSandboxedEnvironment`: `list.clear()` and `list.pop()` raise `SecurityError`;
    other mutation methods still blocked; plain sandbox still allows mutation.
  - template names containing `{...}` raise `UndefinedError` (not `NameError`/
    `ZeroDivisionError`), names stay literal in messages, and inline-if position path works.

## Commands and results (exact)

Run from `app` with `PYTHONPATH=src`, using
`E:\AI接单\Clawhunt-6\delivery\work\8254\.venv\Scripts\python.exe`.

1. Baseline before changes:
   - Command: `python -m pytest -q -p no:cacheprovider`
   - Result: `842 passed in 17.81s`, exit code `0`.

2. Full suite after changes:
   - Command: `python -m pytest -q -p no:cacheprovider`
   - Result: `888 passed in 7.37s` (842 baseline + 46 new), exit code `0`.

3. New regression file only:
   - Command: `python -m pytest -q -p no:cacheprovider tests/test_security_backport.py`
   - Result: `46 passed in 0.29s`, exit code `0`.

4. Red-to-green check (temporary copy of app with the original 3.1.2 production code
   restored; copy deleted afterwards):
   - Command: `python -m pytest -q -p no:cacheprovider tests/test_security_backport.py`
   - Result: `30 failed, 16 passed in 1.03s`, exit code `1`.
   - Failing tests included every xmlattr invalid-key case, all six format redirection cases,
     the custom-`getattr` attr tests, list `clear`/`pop`, and the template-name injection
     tests. This confirms the new tests exercise the fixes.

5. Lint:
   - Command: `python -m flake8 src/jinja2/filters.py src/jinja2/sandbox.py src/jinja2/compiler.py tests/test_security_backport.py`
   - Result: only pre-existing `src/jinja2/compiler.py:1413:17: F811 redefinition of unused
     'finalize' from line 1409` (present at line 1410 in the unmodified copy, confirmed there);
     exit code `1` because of that pre-existing issue. No new flake8 findings.

## Design notes / uncertainties

- `attr` filter: an attribute that exists only through a dynamic `__getattr__` (not visible
  to `inspect.getattr_static`) now yields an undefined value. This is the trade-off for
  preserving the documented "no item lookup" behavior while still delegating existing
  attribute lookup to `environment.getattr`. All 842 baseline tests pass.
- `xmlattr` validates string keys before checking whether the value is skip-worthy, so an
  unsafe key raises `ValueError` even if its value is `None`/`Undefined`. Non-string keys are
  not matched against the regex (they continue through `escape(key)` as before).
- The wrapped format callable is a plain closure, not a bound method; direct-call detection
  in `SandboxedEnvironment.call` was kept as a fallback for raw bound methods supplied via
  template context. Template access to the wrapper's dunder attributes is blocked by the
  sandbox like any other private attribute.
- No `CHANGES.rst`/`docs/` edits were made, to keep the change set minimal and within the
  three allowed production files.
