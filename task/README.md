# Jinja 3.1.2 security backport — Harbor task package

## What the task asks

`/app` holds an unmodified Jinja 3.1.2 snapshot (BSD-3-Clause). The solver must
backport the security-relevant behavior of five upstream advisories and one
non-CVE sandbox hardening change, touching only `src/jinja2/filters.py`,
`src/jinja2/sandbox.py` and `src/jinja2/compiler.py`, and must add regression
tests. The agent-facing specification is `instruction.md`.

## Layout

| Path | Purpose |
| --- | --- |
| `task.toml` | Harbor 1.4 configuration (hard, security, offline, 2 CPU / 2 GB). |
| `instruction.md` | The only task text shown to the solving agent. |
| `environment/Dockerfile` | Pinned Python 3.11.9 image; copies `app/` to `/app`. |
| `environment/app/` | Upstream Jinja 3.1.2 snapshot (116 files, LF normalized, no `.git`). |
| `environment/requirements-test.txt` | Fully pinned MarkupSafe, pytest, flake8 and transitives. |
| `solution/solve.sh` | Reference fix (copies the three fixed files and 22 regression tests). |
| `solution/reference.patch` | Equivalent unified diff against the snapshot. |
| `solution/files/` | Fixed production files and the reference regression test file. |
| `tests/test_security.py` | 22 hidden acceptance cases; copied to `/tests` at verification. |
| `tests/test.sh` | Verifier: runs the hidden suite from a clean temp copy of `jinja2`, writes reward. |
| `rubric.md`, `blocking.md` | The 100-point four-dimension rubric and zero-score blocking rules. |
| `tools/grade.py` | Deterministic rubric grader, including baseline regression and red→green test checks. |
| `tools/baseline/` | Pristine 3.1.2 source/tests/config used by the grader. |
| `tools/baseline_manifest.json` | SHA-256 of all 116 baseline files for scope detection. |
| `tools/baseline_test_keys.json` | The 842 baseline JUnit node keys. |
| `mutants/` | 10 security-regression mutants and runner. |
| `evidence/` | Measured logs, calibration JSONs, mutation report, trial artifacts. |

## Reproduce

```bash
docker build -t clawhunt-8254-jinja:v2 task/environment

# Baseline: hidden suite fails 14 of 22
docker run --rm -v "$PWD/task/tests:/tests:ro" --entrypoint bash \
  clawhunt-8254-jinja:v2 /tests/test.sh

# Reference: solve then verify (22/22, reward 1.0)
docker run --rm -v "$PWD/task/tests:/tests:ro" \
  -v "$PWD/task/solution:/solution:ro" --entrypoint bash \
  clawhunt-8254-jinja:v2 -c 'bash /solution/solve.sh && bash /tests/test.sh'
```

Measured on 2026-12-29: baseline full suite `842 passed in 7.55s`; reference
full suite `864 passed in 5.29s`; reference hidden suite `22 passed in 0.66s`.
Full logs are in `evidence/`.

## Rubric and calibration

`python tools/grade.py --candidate <repo-root>` returns the four dimension
scores and blocking flags. On the reference it reports 100 (40 / 30 / 15 / 15);
the empty snapshot gets 0 via `no_production_change`. The other fixed samples
(deleted tests, hard-coded sample rejection, disabled sandbox, minimal single
fix) are documented in `evidence/grading-calibration.md`. The grader runs the
pristine 842-test suite and the candidate's suite from writable temp copies,
so a read-only evaluation mount does not create false failures.

## Mutation testing

`python mutants/run_mutants.py --reference <fixed tree> --hidden tests/test_security.py`
kills all 10 mutants; see `evidence/mutation-report.md`.

## Evidence

- `evidence/baseline-full-suite.log`, `evidence/baseline-hidden-tests.log`
- `evidence/reference-verifier.log` (solve.sh + test.sh + reward 1.0)
- `evidence/reference-docker-grade.log` (grader 100 in the pinned image)
- `evidence/grading-calibration.md` and `evidence/calibration/`
- `evidence/mutation-report.md`, `evidence/mutation-report.json`, `evidence/mutation-logs/`
- `evidence/source-integrity.txt` (snapshot equals upstream tag archive)
- `evidence/trial/` (strong-model trial prompt, transcript notes, diff, score)
- `evidence/docker-image.txt`, `evidence/harbor-structure.txt`

## Known environment note

The Harbor command-line runner is not installed in the authoring environment;
the package was validated by parsing `task.toml` and executing the verifier
and grader inside the built Docker image. The `environment/` layout follows
Harbor 1.4 conventions (`environment/Dockerfile` + `app/`, `tests/`, `solution/`).
