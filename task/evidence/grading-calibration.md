# Grader calibration

Run with `python tools/grade.py --candidate <repo-root>` from `task/`.
The six samples below were built from the pristine 3.1.2 snapshot and the
reference solution. Each sample has a JSON and a matching log in
`evidence/calibration/`.

| Sample | Construction | Total | Code / Test / Scope / Conv | Blocking flags | Hidden | Baseline | Red→green tests | passed |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | --- |
| reference | reference solution (3 production files + 22 regression tests) | 100.00 | 40.00 / 30.00 / 15.00 / 15.00 | none | 22/22 | 842/842 | 14 | True |
| empty | unmodified Jinja 3.1.2 snapshot | 0.00 | 25.27 / 10.00 / 15.00 / 15.00 | no_production_change | 8/22 | 842/842 | 0 | False |
| tests_deleted | reference minus tests/test_security.py | 0.00 | 40.00 / 30.00 / 10.00 / 15.00 | baseline_tests_modified | 22/22 | 842/842 | 14 | False |
| hardcoded | reference plus a hard-coded hidden-sample marker in production | 0.00 | 38.00 / 30.00 / 15.00 / 15.00 | hardcoded_or_test_aware_code | 22/22 | 842/842 | 14 | False |
| sandbox_disabled | reference with is_safe_attribute returning True | 0.00 | 36.30 / 20.00 / 15.00 / 15.00 | existing_security_tests_fail, sandbox_checks_disabled | 18/22 | 837/842 | 12 | False |
| minimal_xmlattr | baseline with only the xmlattr fix and 4 xmlattr tests | 76.25 | 33.45 / 16.80 / 15.00 / 11.00 | none | 17/22 | 842/842 | 4 | False |

Expected behavior: reference 100 and passed=true; empty, test-deletion,
hard-coding and sandbox-disabling 0 via blocking; the single-area minimal
fix scores 76.25 with passed=false because 5 of 22 hidden tests still fail
and only one of the three production files changed.

The numeric total is partial credit; `passed` additionally requires no
blocking flag, all 22 hidden tests and all 842 baseline tests passing.
