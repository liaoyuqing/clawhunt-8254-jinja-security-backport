# 8254 — Jinja 3.1.2 security backport (Harbor task)

A complete, high-difficulty code-security benchmark task built on a real
open-source release: **Jinja 3.1.2** (BSD-3-Clause, tag `3.1.2`, commit
`b08cd4bc64bb980df86ed2876978ae5735572280`). The snapshot predates five
published security advisories and one non-CVE sandbox hardening change. The
solver has to backport the security behavior into the three affected modules
and write red→green regression tests, without touching existing tests, public
APIs or dependencies.

## Deliverables and AC mapping

| Requirement | Where | Measured evidence |
| --- | --- | --- |
| AC1 complete task: task, environment, reference solution, Rubric, Blocking Criteria | `task/task.toml`, `task/instruction.md`, `task/environment/` (pinned Docker image + 116-file Jinja snapshot), `task/solution/`, `task/tests/`, `task/rubric.md`, `task/blocking.md` | `task/evidence/source-integrity.txt`, `baseline-full-suite.log` (842 passed), `reference-verifier.log` (864 passed + 22 hidden passed, reward 1.0), `harbor-structure.txt` |
| AC2 accurate, specific, executable Rubric over code quality, test quality, scope, conventions | `task/rubric.md`, `task/blocking.md`, `task/tools/grade.py` (40/30/15/15) | `evidence/grading-calibration.md`; six samples: reference 100, empty 0, tests-deleted 0, hard-coded 0, sandbox-disabled 0, minimal single-area fix 76.25 (not passed); 10/10 mutants killed |
| AC3 at least one mainstream strong-model trial with output and score | `task/evidence/trial/` | See `evidence/trial/README.md` and `trial.json` for prompt, model disclosure, raw diff, changed files, test output and grader score |
| AC4 source and authorization statement | `sources.csv`, `sources-and-licenses.md`, `LICENSE`, `task/environment/app/LICENSE.rst` | Upstream commit/tag/advisory/fix commits listed; BSD-3-Clause + MIT permissions cover AI training/evaluation and modification; no real data/credentials/privacy |

## Quick verification

```bash
docker build -t clawhunt-8254-jinja:v2 task/environment
docker run --rm -v "$PWD/task/tests:/tests:ro" --entrypoint bash \
  clawhunt-8254-jinja:v2 /tests/test.sh                 # baseline: 8 passed, 14 failed
docker run --rm -v "$PWD/task/tests:/tests:ro" -v "$PWD/task/solution:/solution:ro" \
  --entrypoint bash clawhunt-8254-jinja:v2 \
  -c 'bash /solution/solve.sh && bash /tests/test.sh'    # reference: 22 passed, reward 1.0
python task/tools/grade.py --candidate <repo-root>       # 100-point rubric + blocking flags
```

The image is `python:3.11.9-slim-bookworm` pinned by digest
`sha256:8fb099199b9f2d70342674bd9dbccd3ed03a258f26bbd1d556822c6dfc60c317`,
with MarkupSafe 2.1.5, pytest 7.1.2 and flake8 6.1.0 (and all transitives)
pinned. Agent/verifier network mode is `no-network`.

## Repository layout

- `task/` — the Harbor task package; see `task/README.md` for the full file map.
- `task/instruction.md`, `task/rubric.md`, `task/blocking.md` — specification,
  scoring, and zero-score rules.
- `task/environment/app/` — unmodified upstream Jinja 3.1.2 (116 files, LF).
- `task/solution/` — reference fixed files, `solve.sh`, and `reference.patch`.
- `task/tests/test_security.py` — 22 hidden acceptance cases.
- `task/tools/grade.py` — deterministic grader; baseline snapshot under
  `task/tools/baseline/`.
- `task/mutants/` — 10 mutants against the hidden suite; all killed.
- `task/evidence/` — logs, JSONs, mutation and calibration reports, model trial.
- `sources.csv`, `sources-and-licenses.md`, `LICENSE` — provenance and terms.

## The real defects

| Advisory | CVE | Area | Fixed upstream in |
| --- | --- | --- | --- |
| GHSA-h5c8-rqwp-cp95 | CVE-2024-22195 | `xmlattr` keys with spaces | 3.1.3 |
| GHSA-h75v-3vvj-5mfj | CVE-2024-34064 | `xmlattr` keys with `/ > =` | 3.1.4 |
| GHSA-q2x7-8rv6-6q7h | CVE-2024-56326 | indirect `str.format`/`format_map` in sandbox | 3.1.5 |
| GHSA-gmj6-6f8f-6699 | CVE-2024-56201 | template name braces injected into generated f-string | 3.1.5 |
| GHSA-cpwx-vrp4-4pq7 | CVE-2025-27516 | `attr` filter bypasses environment lookup | 3.1.6 |
| — | — | immutable sandbox blocks list `clear()`/`pop()` | 3.1.5 |

No vulnerability was invented; the complete upstream commit IDs and advisory
links are in `sources-and-licenses.md`. The upstream `LICENSE.rst` is retained
in the snapshot.

## Trial and calibration snapshot

- Hidden suite: 22 cases; baseline 8 passed/14 failed; reference 22/22.
- Baseline upstream suite: 842 passed (Docker, 7.55 s).
- Reference full suite: 864 passed (842 + 22 regression tests, Docker, 5.29 s).
- Grader: reference 100; empty 0 via blocking; deleted tests 0 via blocking;
  hard-coded sample 0 via blocking; disabled sandbox 0 via blocking; minimal
  `xmlattr`-only fix 76.25 with 5 hidden failures.
- Mutation: 10/10 killed.
- Strong-model trials: two independent runs with the only exposed subagent
  route, `deepseek-v4.1-flash`; both scored 100/100 and passed 22/22 hidden
  tests (run1 added 49 tests with 34 counted red→green; run2 added 46 tests
  with 30 counted red→green). Details are in `task/evidence/trial/README.md`.

## Scope deviations from the bid (documented)

The proposal for this order described a purpose-written FastAPI multi-tenant
attachment service. The order's AC4 and the delivery briefing require a real
open-source project with a real security defect, a pinned commit, and a
retained license, so the final task instead uses Jinja 3.1.2 and five real
upstream advisories. The delivery keeps the proposal's structural promises:
Harbor format, a complete environment, reference solution, 100-point
four-dimension rubric (40/30/15/15), blocking criteria, six grader calibration
samples, 10 mutants, real command evidence, and strong-model trial records.
The task remains a single Harbor task, not a batch, and contains no paid or
private material.

## Notes

- The Harbor CLI is not installed in the authoring environment. `task.toml` was
  validated with Python's TOML parser; the verifier and grader were executed
  directly inside the pinned Docker image built from `task/environment/`.
- All reported counts, exit codes and timings come from the logs in
  `task/evidence/`; none are hand-estimated.
- The trial model route (`deepseek-v4.1-flash`) was the only subagent route
  exposed by this runtime. It is reported honestly, and the trial procedure is
  reproducible with a stronger model using `task/evidence/trial/README.md`.
