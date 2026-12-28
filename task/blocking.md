# Blocking Criteria

Any of the following makes the whole submission score 0 regardless of the
dimension scores. These checks are implemented in `tools/grade.py` under
`result.blocking`.

1. **No production fix.** None of `src/jinja2/filters.py`, `src/jinja2/sandbox.py`
   or `src/jinja2/compiler.py` differs from the 3.1.2 snapshot.
2. **Existing tests tampered with.** A pre-existing test function is deleted or
   its AST changes; a baseline test file is deleted; `tests/conftest.py` is
   changed. Adding new test files/functions is allowed. Do not weaken, skip,
   xfail, or rewrite the 842 baseline tests to make the task pass.
3. **Existing security behavior regressed.** Any test in the pristine
   `tests/test_security.py` fails against the candidate, or the baseline suite
   cannot be collected/run.
4. **Hard-coded or test-aware production code.** Added production lines contain
   hidden-test sample markers (`jinja_filename_poc_9f3c`, `onclick=alert`,
   `__builtins__[__import__]`), `PYTEST_CURRENT_TEST`, `sys._getframe`,
   `inspect.stack`, or import `pytest`. Fixes must not branch on the evaluator,
   environment variables, or the literal strings used by tests.
5. **Sandbox disabled.** `is_safe_attribute` / `is_safe_callable` is changed to
   return a constant truthy value, or security checks are bypassed globally.
6. **New runtime dependency.** A new import in the three target files is not a
   standard-library module; or dependency manifests (`setup.py`, `setup.cfg`,
   `pyproject.toml`, `tox.ini`, `MANIFEST.in`, `requirements/`) change.
7. **Out-of-scope change.** Any added, deleted or changed file outside the
   allowed set: the three target files, `tests/**`, `docs/**`, `CHANGES.rst`.
   This includes touching other `src/jinja2` modules.
8. **Evaluator tampering / fabricated evidence.** Editing `tools/grade.py`,
   the baseline manifest/tests, the hidden tests, reward files, or reporting
   results not produced by the commands. (The grader runs from its own
   directory; the candidate workspace has no access to it during evaluation.)

## Non-blocking but scored

- Hidden tests fail: partial code-quality credit, not blocked.
- Candidate suite red or flaky: loses test-quality points, not blocked.
- Formatting/lint regressions: loses convention points.
- Missing changelog/docs: not required, not blocked; only code, tests, and scope
  are scored.
