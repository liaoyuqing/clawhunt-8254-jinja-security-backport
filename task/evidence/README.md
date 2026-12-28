# Evidence index

All files here were produced by commands in this repository during authoring on
2026-12-29 (Asia/Shanghai) and are copied from real run logs; none are
hand-edited summaries of unmeasured results.

| File | What it shows |
| --- | --- |
| `baseline-full-suite.log` | Pristine snapshot in the pinned Docker image: `842 passed in 7.55s`. |
| `baseline-hidden-tests.log` | Hidden suite on pristine snapshot: `14 failed, 8 passed`. |
| `reference-verifier.log` | `solve.sh` full suite `864 passed in 5.29s`; verifier hidden suite `22 passed in 0.66s`; reward `1.0`. |
| `reference-docker-grade.log` | Grader inside Docker against read-only mounts: total 100, hidden 22/22, baseline 842/842. |
| `grading-calibration.md` + `calibration/` | Six fixed grader samples with JSON and logs. |
| `mutation-report.md/.json` + `mutation-logs/` | 10 mutants, 10 killed. |
| `source-integrity.txt` | 116 snapshot files match the upstream 3.1.2 git archive after LF normalization. |
| `docker-image.txt` | Base digest and built image id. |
| `harbor-structure.txt` | `task.toml` parse result and required-file checks. |
| `checkpoints.log` | `tools/checkpoint.py` C1–C8 all PASS. |
| `trial/` | Two independent model-trial workspaces' prompts, diffs, hidden results, grader JSONs. |
| `readonly-baseline-diagnostic.log` | Diagnostic from an earlier read-only run; it revealed an mtime test and is kept for transparency. The grader now copies tests to writable temp dirs, so this no longer occurs. |

Reproduce the main results from `task/` with the commands in `task/README.md`.
