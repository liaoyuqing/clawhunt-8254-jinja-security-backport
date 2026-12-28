# Jinja 3.1.2 security hardening: sandbox, attr filter, autoescape, compiler

## Context

`/app` contains a pinned snapshot of the Jinja template engine, version 3.1.2
(upstream `pallets/jinja`, BSD-3-Clause; `LICENSE.rst` is included). A service
that renders untrusted templates uses this pinned release. A security review
found that the release predates several security fixes shipped in Jinja
3.1.3, 3.1.4, 3.1.5 and 3.1.6. Your job is to backport the security-relevant
behavior into this snapshot and add regression tests.

The environment is offline and has Python 3.11.9, MarkupSafe 2.1.5, pytest
7.1.2 and flake8 6.1.0. Run the existing suite with:

```bash
cd /app
PYTHONPATH=/app/src python -m pytest -q -p no:cacheprovider
```

The unmodified snapshot passes 842 tests. Do not add dependencies and do not
rely on network access.

## Required security behavior

1. **`xmlattr` filter must reject dangerous attribute names.** Keys containing
   ASCII whitespace (space, tab, newline, carriage return, form feed, vertical
   tab) or any of `/`, `>`, `=` must raise `ValueError`. Values must still be
   HTML-escaped, `None` and `Undefined` values skipped, and punctuation legal
   in attribute names (for example `-`, `_`, `:` and `@`) must remain usable.
2. **Sandboxed `str.format` and `str.format_map` must always be sandboxed.**
   Any reference to a bound `format`/`format_map` method obtained by sandboxed
   template code (attribute access, subscript fallback, the `attr` filter, or
   storage in a namespace and later passed to a filter) must use the
   sandboxed formatter, so unsafe attribute access raises `SecurityError`
   instead of leaking Python internals. Normal formatting and Markup escaping
   must keep working.
3. **The `attr` filter must respect the environment's attribute lookup.** It
   must apply sandbox checks (and the format wrapping above) rather than a raw
   Python `getattr`. Safe attributes must still be readable and missing
   attributes must still produce an undefined value.
4. **Immutable sandbox must block mutable sequence mutation.** In
   `ImmutableSandboxedEnvironment`, calling `clear()` or `pop()` on a list
   must raise `SecurityError`, like the already-blocked `append`, `remove`,
   `sort`, `reverse`, `insert` and `extend`.
5. **Template names must not become generated Python code.** A template name
   (or position) containing `{` or `}` must be escaped when it is embedded in
   generated error messages. Loading a template whose name is `{bad}` and
   whose body performs a missing import must raise the normal `UndefinedError`
   (not `NameError`/`SyntaxError`); a name containing an f-string expression
   must never execute that expression.

## Constraints

- Production changes are limited to `src/jinja2/filters.py`,
  `src/jinja2/sandbox.py` and `src/jinja2/compiler.py`. You may add or update
  files under `tests/` and `docs/`, and update `CHANGES.rst`; no other file
  may be added, changed or deleted.
- Do not add a runtime dependency. New imports in the three production files
  must be standard-library modules.
- Keep public APIs and `__all__` unchanged. Existing tests must stay intact:
  do not edit, delete, skip or xfail existing test functions or
  `tests/conftest.py`. Add new regression tests instead, in new files or as
  new functions.
- Do not make production code branch on test-runner state, environment
  variables, stack inspection, or the specific sample strings used by the
  security checks. Fix the root causes, not the samples.
- No network access, telemetry, or subprocesses in the library code.

## Deliverable and evaluation

Leave the patched working tree in `/app`, with your regression tests passing
alongside all 842 pre-existing tests. Evaluation runs hidden security tests
and a 100-point rubric: code quality 40 (behavior, existing tests, change
quality), test quality 30 (new tests that fail before and pass after the fix,
determinism, coverage breadth), change scope 15 and code conventions 15.
Any blocking violation (tampering with existing tests, hardcoding samples,
disabling sandbox checks, adding dependencies, or out-of-scope edits) scores
zero for the whole task.

## Source

Upstream: <https://github.com/pallets/jinja> at tag `3.1.2`, commit
`b08cd4b` (full hash and license in the task repository's
`sources-and-licenses.md`). The snapshot is unmodified apart from being made
available to the agent; the security fixes are the reference solution, not the
starting state.
