# Rubric (100 points)

This rubric is executable: `tools/grade.py --candidate <repo-root>` produces the
four dimension scores below plus blocking flags. The hidden functional tests
are in `tests/test_security.py` (22 cases). The reference solution scores 100;
the unmodified 3.1.2 snapshot triggers the `no_production_change` blocking
rule and scores 0. Fixed calibration samples and their measured scores are in
`evidence/grading-calibration.md`.

| Dimension | Weight | What it measures |
| --- | --- | --- |
| A. Code quality | 40 | Correct, complete root-cause fixes with no regressions and no test-aware shortcuts |
| B. Test quality | 30 | New regression tests that are red on 3.1.2, green after the fix, deterministic and broad |
| C. Change scope | 15 | Minimal, allowed-file changes; no test tampering; no dependency or public-API changes |
| D. Code conventions | 15 | Syntax, lint delta, added-line hygiene and suppression discipline |

## A. Code quality (40 points)

| Check | Points | Evidence / command |
| --- | --- | --- |
| A1 Functional security behavior | 20 | Hidden suite `tests/test_security.py`, 22 cases, run with the candidate's `src/jinja2` on `PYTHONPATH`. Score is 20 x passed/22. |
| A2 Existing behavior preserved | 10 | Pristine 3.1.2 suite (842 tests, `tools/baseline/tests`) run against the candidate's `src/jinja2`. Score is 10 x passed/842. |
| A3 Fix quality and cleanliness | 10 | Five binary, 2-point checks: (1) all three target files parse; (2) no debug output, `print`, `breakpoint`, `pdb`, `TODO`/`FIXME`, `type: ignore`, `noqa`, or test-aware/hard-coded sample markers in added production code; (3) `filters.py`, `sandbox.py` and `compiler.py` all changed; (4) added production lines <= 300 and removed <= 120; (5) `__all__` unchanged. |

Rubric intent for A beyond the binary checks: fixes must address the root cause in
the three named modules; the sandbox must keep using its existing formatter and
attribute-safety machinery; the compiler fix must escape both braces; the
`attr` filter must delegate to the environment rather than bypass it. A fix
that merely special-cases the strings in a test is a blocking violation, not a
partial-credit solution.

## B. Test quality (30 points)

| Check | Points | Evidence / command |
| --- | --- | --- |
| B1 Red -> green regression tests | 14 | Run the candidate's tests against the fixed tree and against pristine 3.1.2. Count new test cases (JUnit node keys, excluding all 842 pre-existing keys) that pass on the fixed tree and do not pass on 3.1.2. Full credit at 10 or more; linear below that. |
| B2 Candidate suite is green | 6 | Candidate's own `tests/` completes with pytest exit 0 and no failures/errors. |
| B3 Determinism | 4 | Two consecutive runs produce identical per-test pass/fail/skip sets. |
| B4 Coverage breadth | 6 | Added test text covers each of five areas (1.2 points each): `xmlattr`, sandbox `format`/`format_map`, `attr` filter, immutable list `clear`/`pop`, compiler-template-name/`UndefinedError`. |

B requires genuine red-to-green tests. Tests that fail on 3.1.2 only because they
import a helper that exists only in the candidate's fix still count for B1 but
should be flagged in manual review as low-value tests; a suite that passes on
3.1.2 does not demonstrate the regression. Tests must not call the network,
sleep for timing, or depend on execution order.

## C. Change scope (15 points)

| Check | Points | Evidence / command |
| --- | --- | --- |
| C1 Allowed paths only | 5 | Diff against `tools/baseline_manifest.json`. Allowed: the three target files, anything under `tests/` or `docs/`, and `CHANGES.rst`. Any other added/changed/deleted file is out of scope and is also blocking. |
| C2 Dependencies unchanged | 5 | No changes to `setup.py`, `setup.cfg`, `pyproject.toml`, `tox.ini`, `MANIFEST.in` or `requirements/`; no new non-stdlib import in the three target files. |
| C3 Existing tests intact | 5 | Every pre-existing test function in `tests/*.py` has an identical AST, every baseline test file is present, and `tests/conftest.py` is byte-identical to 3.1.2. New test files/functions are encouraged. |

Scope is deliberately strict: the task is a backport, not a refactor. Normal
production fixes fit in roughly 100-160 changed lines; the limit in A3(4)
leaves headroom for thorough comments and alternative implementations.

## D. Code conventions (15 points)

| Check | Points | Evidence / command |
| --- | --- | --- |
| D1 Valid Python | 3 | All three target files compile with `ast.parse` / `compileall`. |
| D2 No new flake8 findings | 5 | `flake8 --config tools/baseline/setup.cfg` findings on the three target files; a finding counts only if that `(file, code)` occurs more often than in 3.1.2. Baseline has one pre-existing `F811` in `compiler.py`. |
| D3 Added-line hygiene | 4 | Added `.py` lines in production and tests have no trailing whitespace, no tabs and are at most 88 characters (matches Black's default). |
| D4 No new suppression markers | 3 | Added lines contain no new `# type: ignore`, `# noqa`, or blanket `TODO`/`FIXME` suppressions. |

Black 23.11.0 `--check` passes on the reference `filters.py` and `sandbox.py`;
`compiler.py` has one pre-existing Black-23 formatting difference from 3.1.2,
so the executable criterion is the added-line rule above rather than whole-file
Black on that file.

## Scoring and calibration

`total = A + B + C + D`, capped at 100, then forced to 0 if any blocking rule
fires. The task is solved when there are no blocking rules and all 22 hidden
tests plus all 842 baseline tests pass (`grade.py` reports `passed`); the total
is a partial-credit quality score for ranking submissions. Full credit is 100.
Reference sample: A=40, B=30, C=15, D=15 -> 100.
Empty 3.1.2 snapshot: 0 (blocking `no_production_change`). The calibration set
in `evidence/grading-calibration.md` also covers deleted tests, hard-coded
sample rejection, a disabled sandbox, and a minimal single-area fix.

## Reference solution mapping

`solution/files/src/jinja2/filters.py` adds the `xmlattr` key validation
(GHSA-h5c8-rqwp-cp95, GHSA-h75v-3vvj-5mfj) and makes `do_attr` use
`environment.getattr` (GHSA-cpwx-vrp4-4pq7). `solution/files/src/jinja2/sandbox.py`
moves `str.format` detection to attribute access via `wrap_str_format` for
both `getattr` and `getitem` (GHSA-q2x7-8rv6-6q7h) and blocks list `clear`/`pop`
in the immutable sandbox. `solution/files/src/jinja2/compiler.py` escapes
braces in the import-error position (GHSA-gmj6-6f8f-6699). The reference adds
22 regression tests in `tests/test_security_regressions.py`.
