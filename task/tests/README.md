# Hidden acceptance tests

`test_security.py` contains 22 cases (pytest counts parametrized cases
individually) across the five required security areas:

- 9 parametrized `xmlattr` invalid-key cases plus escaping and namespaced
  attribute compatibility cases;
- immutable sandbox blocks `list.clear()`/`list.pop()` and keeps existing
  mutation blocking;
- sandbox format references passed to a filter, obtained by subscript, or
  obtained through `attr('format')` must still raise `SecurityError`;
- `format_map` references must be sandboxed; ordinary formatting and Markup
  escaping must still work;
- template names containing `{`/`}` must raise `UndefinedError` and must not
  execute the embedded Python expression.

Run them against a workspace with:

```bash
PYTHONPATH=/app/src python -m pytest -q -p no:cacheprovider \
  /tests/test_security.py
```

The verifier (`test.sh`) copies only `/app/src/jinja2` into a temp directory
and runs the suite with that copy on `PYTHONPATH`, so files the candidate adds
elsewhere in `/app/src` cannot influence the result. The hidden test file is
mounted at verification time and is not present in the solver workspace.

Expected results: baseline 8 passed / 14 failed; reference 22 passed.
