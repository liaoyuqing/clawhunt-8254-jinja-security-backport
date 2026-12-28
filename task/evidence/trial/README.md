# Strong-model trials

## Model disclosure

Two independent trials were run with the only subagent model route exposed by
this DSH runtime: `opencode2738215720/deepseek-v4.1-flash` (provider
`opencode2738215720`, DeepSeek V4.1 Flash). This is a mainstream model, but it
was not a customer-designated flagship route; the result is reported as-is.
Token usage was not exposed to the delegating agent and is not claimed; wall
time below is measured from trial workspace creation to the last write of the
model's notes (about 19 minutes for run1 and 17 minutes for run2).

## Method

Each trial received a clean copy of `task/environment/app` (the unmodified
3.1.2 snapshot) plus `instruction.md`; no hidden tests, reference solution,
grader, or upstream history was in the trial workspace. The prompt forbade
network access and reads outside the run directory. After the model stopped,
the delegating agent captured its diff, ran the hidden suite and the full
grader against the stopped tree, and stored the raw outputs in the run folder.
The prompts are `run1/prompt.md` and `run2/prompt.md`; the model's own notes
are `run1/trial-notes.md` and `run2/trial-notes.md`.

## Results

| | run1 | run2 |
| --- | --- | --- |
| Model route | `opencode2738215720/deepseek-v4.1-flash` | same |
| Production files modified | `filters.py`, `sandbox.py`, `compiler.py` | same |
| Added regression file | `tests/test_security_hardening.py` (49 cases) | `tests/test_security_backport.py` (46 cases) |
| Baseline suite | 842 passed | 842 passed |
| Model's full suite (reported) | 891 passed, exit 0 | 888 passed, exit 0 |
| Hidden suite (re-graded) | 22 passed, exit 0, 0.34 s | 22 passed, exit 0, 0.45 s |
| Baseline suite (re-graded) | 842 passed | 842 passed |
| New red→green tests counted by grader | 34 | 30 |
| Grader total | **100.0** (40/30/15/15) | **100.0** (40/30/15/15) |
| Blocking flags | none | none |
| `passed` | true | true |

Raw evidence per run: `diff.patch`, `changed-files.txt`, `trial-notes.md`,
`prompt.md`, `hidden-tests.log`, `grade.log`, `grade.json`, `trial.json`.

## Observations and limitations

- Both attempts solved all 22 hidden tests and scored 100/100. The task is
  therefore solvable end-to-end by this model; it does not demonstrate a high
  failure rate for this model. The two attempts took different implementation
  routes (run1 kept `format_string`/`inspect_format_method` and wrapped at
  lookup; run2 used `wrap_str_format` plus `getattr_static` in the attr filter),
  and both passed the same rubric, which supports the rubric's
  implementation-independence.
- The trials used the full `instruction.md`, which states the required
  behaviors. A harder variant could withhold the behavior list and require
  root-cause discovery from a symptom report; that variant is not what was
  scored here.
- Candidate-reported test counts in the model notes differ slightly in wall
  time from the re-grading runs; the authoritative numbers are the JSON files
  in this folder (re-graded by the delegating agent).
- No hidden-test access or network use was observed in the model notes or the
  captured diffs; the environment had the tests outside the trial workspace.
