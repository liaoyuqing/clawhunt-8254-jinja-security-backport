# Mutation testing report

Total mutants: 10; killed: 10; surviving: none.

Command: `python mutants/run_mutants.py --reference <fixed-tree> --hidden tests/test_security.py`.

| ID | Production file | Mutation | Result | Hidden-test exit |
| --- | --- | --- | --- | --- |
| M01 | src/jinja2/filters.py | xmlattr regex narrowed to ASCII whitespace only; misses /, > and =. | killed | 1 |
| M02 | src/jinja2/filters.py | xmlattr key validation removed entirely. | killed | 1 |
| M03 | src/jinja2/sandbox.py | sandbox getitem fallback no longer wraps str.format references. | killed | 1 |
| M04 | src/jinja2/sandbox.py | sandbox getattr no longer wraps str.format references. | killed | 1 |
| M05 | src/jinja2/sandbox.py | wrap_str_format leaves str.format_map unwrapped. | killed | 1 |
| M06 | src/jinja2/filters.py | attr filter bypasses environment.getattr again. | killed | 1 |
| M07 | src/jinja2/sandbox.py | immutable sandbox no longer treats list clear/pop as mutating. | killed | 1 |
| M08 | src/jinja2/compiler.py | compiler embeds raw template position instead of escaping braces. | killed | 1 |
| M09 | src/jinja2/compiler.py | compiler escapes only opening braces in template positions. | killed | 1 |
| M10 | src/jinja2/sandbox.py | sandbox is_safe_attribute always returns True. | killed | 1 |

Each mutant is applied to a fresh copy of the reference tree; the hidden
suite is then run with the mutant. A non-zero exit (at least one failed
hidden test) means the mutant was killed. Raw logs: `evidence/mutation-logs/`.
