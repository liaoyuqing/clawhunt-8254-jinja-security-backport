# Sources, provenance, and licensing

## 1. Baseline project

- Project: **Jinja** (Python template engine), upstream <https://github.com/pallets/jinja>.
- Baseline: **tag `3.1.2`**, release commit
  `b08cd4bc64bb980df86ed2876978ae5735572280` (2022-04-28).
- License: **BSD-3-Clause**, copyright 2007 Pallets. The complete upstream
  `LICENSE.rst` is retained at `task/environment/app/LICENSE.rst`; the snapshot
  also retains `README.rst`, `CHANGES.rst`, `CONTRIBUTORS.txt` and the upstream
  test suite.
- Snapshot location: `task/environment/app/` in this repository. It contains the
  same 116 files as the upstream tag tree (no `.git` history); text files were
  normalized to LF line endings for cross-platform reproducibility. No
  vulnerability was invented and no upstream code was modified in the starting
  state. The starting state is the genuinely vulnerable 3.1.2 release.
- Fixed state used for the reference solution: the security-relevant upstream
  commits listed below, applied in spirit to 3.1.2. The reference solution files
  are in `task/solution/files/` and the equivalent patch is
  `task/solution/reference.patch`.

## 2. Real security defects in the baseline

| Advisory | CVE | Defect in 3.1.2 | Upstream fix | Fix commit | Task files |
| --- | --- | --- | --- | --- | --- |
| GHSA-h5c8-rqwp-cp95 | CVE-2024-22195 | `xmlattr` accepted attribute keys containing spaces, allowing attribute injection | 3.1.3 | `7dd3680e6eea0d77fde024763657aa4d884ddb23` | `filters.py` |
| GHSA-h75v-3vvj-5mfj | CVE-2024-34064 | `xmlattr` accepted `/`, `>` and `=` in attribute keys | 3.1.4 | `d655030770081e2dfe46f90e27620472a502289d` | `filters.py` |
| GHSA-q2x7-8rv6-6q7h | CVE-2024-56326 | sandbox missed indirect calls to `str.format`/`format_map` obtained via attribute access | 3.1.5 | `91a972f5808973cd441f4dc06873b2f8378f30c7` | `sandbox.py` |
| GHSA-gmj6-6f8f-6699 | CVE-2024-56201 | template names containing braces injected into generated f-string error messages | 3.1.5 | `767b23617628419ae3709ccfb02f9602ae9fe51f` | `compiler.py` |
| GHSA-cpwx-vrp4-4pq7 | CVE-2025-27516 | `attr` filter bypassed environment attribute lookup, defeating sandbox wrapping | 3.1.6 | `065334d1ee5b7210e1a0a93c37238c86858f2af7` | `filters.py` |
| (non-CVE hardening) | - | immutable sandbox did not block `list.clear()` / `list.pop()` | 3.1.5 | `b5120582706b9e997cfd3277b02a32fd35b1c9d4` | `sandbox.py` |

Advisory pages:
<https://github.com/advisories/GHSA-h5c8-rqwp-cp95>,
<https://github.com/advisories/GHSA-h75v-3vvj-5mfj>,
<https://github.com/advisories/GHSA-q2x7-8rv6-6q7h>,
<https://github.com/advisories/GHSA-gmj6-6f8f-6699>,
<https://github.com/advisories/GHSA-cpwx-vrp4-4pq7>.
The corresponding releases/commits are <https://github.com/pallets/jinja/releases/tag/3.1.6>
and the commits above. The task's `instruction.md` describes the required
properties without requiring the solver to look up the advisories; the hidden
tests encode the same properties.

## 3. Authorization for AI training and evaluation

Jinja is distributed under the BSD-3-Clause license. The license permits use,
reproduction, modification, and redistribution of the source and derivative
works, subject to retaining the copyright notice, the license text, and the
disclaimer. It contains no field-of-use restriction, so the baseline snapshot,
the reference solution, the accompanying regression tests, and the task
documentation may be used for AI model training and evaluation as well as for
modification and redistribution. The upstream `LICENSE.rst` is included in the
snapshot and must be retained with any derivative of the upstream code.

The original task packaging in this repository (instruction, Dockerfile, hidden
tests, grader, rubric, documentation, and the reference test file) is released
by Northwind under the **MIT License**; the text is in `LICENSE` at the
repository root. It may likewise be used, modified, and redistributed for AI
training and evaluation.

The task contains no real production data, no credentials, no private personal
data, and no paid third-party content. All test fixtures are small synthetic
strings; the only names present are public upstream project/contributor names.

## 4. Runtime and test dependencies

| Component | Version | License | Purpose |
| --- | --- | --- | --- |
| Python base image | `python:3.11.9-slim-bookworm` digest `sha256:8fb099199b9f2d70342674bd9dbccd3ed03a258f26bbd1d556822c6dfc60c317` | PSF-2.0, Debian/DFSG licenses | container runtime |
| MarkupSafe | 2.1.5 | BSD-3-Clause | Jinja runtime dependency |
| pytest | 7.1.2 | MIT | test runner (task and verifier) |
| flake8 | 6.1.0 | MIT | lint checks in the rubric grader |
| attrs, iniconfig, packaging, pluggy, py, tomli | pins in `task/environment/requirements-test.txt` | MIT / BSD-2-Clause / Apache-2.0 (per package) | transitive pytest dependencies |

`task/environment/requirements-test.txt` pins the full installed set so image
builds are reproducible. The task runs fully offline at agent/verifier time.

## 5. Provenance of the task package

- `task/environment/app/` — upstream Jinja 3.1.2 snapshot, BSD-3-Clause.
- `task/instruction.md`, `task/rubric.md`, `task/blocking.md`, `task/task.toml` —
  original Northwind task definition, MIT.
- `task/tests/test_security.py` — 22 hidden acceptance cases derived from the
  upstream regression tests for the advisories above plus the issue's
  immutable-sequence regression, MIT.
- `task/tools/grade.py` and `task/tools/baseline/` — deterministic rubric grader
  and the pristine 3.1.2 test/config snapshot it uses; MIT for the grader,
  BSD-3-Clause for the upstream files inside `baseline/`.
- `task/solution/` — reference fix files and patch derived from the upstream
  commits, BSD-3-Clause; reference regression test file, MIT.
- `task/evidence/` — measured logs, calibration runs, mutation report, and the
  model trial transcript/score, MIT.

## 6. Reproducibility checks

See `task/evidence/source-integrity.txt` for the file-count and hash comparison
against upstream tag 3.1.2, the Docker build output, the 842-test baseline run,
and the anonymous repository read check recorded at delivery time.
