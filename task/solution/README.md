# Reference solution

`solve.sh` copies the three fixed production files and the 22 regression tests
from `files/` into `/app`, then runs the full suite with
`PYTHONPATH=/app/src`. It uses only the standard library plus the pinned test
dependencies.

`reference.patch` is the equivalent unified diff against the pristine 3.1.2
snapshot. It was verified with `git apply --check` on a clean copy and the
hidden suite passes 22/22 after applying it.

| File | Upstream security change represented |
| --- | --- |
| `files/src/jinja2/filters.py` | xmlattr key validation (GHSA-h5c8-rqwp-cp95, GHSA-h75v-3vvj-5mfj); `attr` filter delegates to `environment.getattr` (GHSA-cpwx-vrp4-4pq7) |
| `files/src/jinja2/sandbox.py` | `wrap_str_format` for `format`/`format_map` at attribute and subscript access (GHSA-q2x7-8rv6-6q7h); immutable sequence blocks `clear`/`pop` |
| `files/src/jinja2/compiler.py` | escape braces in the template position embedded in the generated import-error message (GHSA-gmj6-6f8f-6699) |
| `files/tests/test_security_regressions.py` | 22 red→green regression tests (14 of them fail on the baseline) |

Commands used in the container:

```bash
bash /solution/solve.sh
bash /tests/test.sh
```

Measured: upstream suite 864 passed (842 pre-existing + 22 added), hidden
suite 22 passed, verifier reward 1.0, exit 0. See `../evidence/`.
