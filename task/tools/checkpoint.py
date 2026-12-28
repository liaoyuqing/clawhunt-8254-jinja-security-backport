#!/usr/bin/env python3
"""End-to-end checkpoints for the Jinja 3.1.2 security backport task."""
from __future__ import annotations
import json, os, re, shutil, subprocess, sys, tempfile, tomllib
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
APP = TASK / 'environment' / 'app'

def run(cmd, cwd=None, env=None, timeout=900):
    e = os.environ.copy()
    if env:
        e.update(env)
    return subprocess.run(cmd, cwd=None if cwd is None else str(cwd), env=e, text=True, capture_output=True, timeout=timeout)

def main() -> int:
    failures = []
    def check(name, ok, detail):
        print(f"[{name}] {'PASS' if ok else 'FAIL'} {detail}")
        if not ok:
            failures.append(name)

    required = ['task.toml','instruction.md','rubric.md','blocking.md','environment/Dockerfile','environment/app/src/jinja2/filters.py','environment/app/LICENSE.rst','solution/solve.sh','solution/reference.patch','tests/test.sh','tests/test_security.py','tools/grade.py','mutants/mutants.json']
    data = tomllib.loads((TASK / 'task.toml').read_text(encoding='utf-8'))
    missing = [r for r in required if not (TASK / r).is_file()]
    check('C1', not missing and data.get('schema_version') == '1.4' and data.get('task', {}).get('name') == 'northwind/jinja-312-security-backport', f"task.toml schema={data.get('schema_version')} missing={missing}")

    app_files = sum(1 for p in APP.rglob('*') if p.is_file())
    license_text = (APP / 'LICENSE.rst').read_text(encoding='utf-8')
    license_ok = 'Redistribution and use in source and binary forms' in license_text
    check('C2', app_files == 116 and license_ok and '3.1.2' in (APP / 'src' / 'jinja2' / '__init__.py').read_text(encoding='utf-8'), f'app_files={app_files} license=BSD-3-Clause-text version=3.1.2')

    with tempfile.TemporaryDirectory(prefix='jinja-checkpoints-') as td:
        tdp = Path(td)
        hidden = TASK / 'tests' / 'test_security.py'
        ini = TASK / 'tests' / 'pytest.ini'
        base_env = {'PYTHONPATH': str(APP / 'src'), 'PYTHONDONTWRITEBYTECODE': '1'}
        p = run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-c', str(ini), str(hidden)], cwd=tdp, env=base_env)
        out = (p.stdout or '') + (p.stderr or '')
        ok = p.returncode == 1 and '14 failed' in out and '8 passed' in out
        check('C3', ok, 'baseline hidden: ' + (out.strip().splitlines()[-1] if out.strip() else 'no output'))

        ref = tdp / 'reference'
        shutil.copytree(APP, ref, ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache'))
        for rel in ['src/jinja2/filters.py', 'src/jinja2/sandbox.py', 'src/jinja2/compiler.py', 'tests/test_security_regressions.py']:
            shutil.copy2(TASK / 'solution' / 'files' / rel, ref / rel)
        g = run([sys.executable, str(TASK / 'tools' / 'grade.py'), '--candidate', str(ref), '--name', 'checkpoint-reference', '--json', str(tdp / 'grade.json')])
        gd = json.loads((tdp / 'grade.json').read_text(encoding='utf-8')) if (tdp / 'grade.json').exists() else {}
        ok = g.returncode == 0 and gd.get('total') == 100.0 and gd.get('passed') is True and gd.get('hidden', {}).get('passed') == 22 and gd.get('baseline_tests', {}).get('passed') == 842
        check('C4', ok, f"reference grade total={gd.get('total')} hidden={gd.get('hidden', {}).get('passed')}/22 baseline={gd.get('baseline_tests', {}).get('passed')}/842")

        m = run([sys.executable, str(TASK / 'mutants' / 'run_mutants.py'), '--reference', str(ref), '--hidden', str(hidden), '--json', str(tdp / 'mutation.json'), '--log-dir', str(tdp / 'mutation-logs')])
        md = json.loads((tdp / 'mutation.json').read_text(encoding='utf-8')) if (tdp / 'mutation.json').exists() else {}
        check('C5', m.returncode == 0 and md.get('killed') == 10 and md.get('total') == 10 and not md.get('surviving'), f"mutants killed={md.get('killed')}/{md.get('total')} surviving={md.get('surviving')}")

    expected = {'reference': 100.0, 'empty': 0.0, 'tests_deleted': 0.0, 'hardcoded': 0.0, 'sandbox_disabled': 0.0, 'minimal_xmlattr': 76.25}
    cal = TASK / 'evidence' / 'calibration'
    actual = {}
    for name in expected:
        path = cal / f'grade-{name}.json'
        actual[name] = json.loads(path.read_text(encoding='utf-8')).get('total') if path.exists() else None
    check('C6', actual == expected, f"calibration totals={actual}")

    integrity = (TASK / 'evidence' / 'source-integrity.txt').read_text(encoding='utf-8') if (TASK / 'evidence' / 'source-integrity.txt').exists() else ''
    check('C7', 'MATCH' in integrity and 'upstream files (git archive): 116' in integrity and 'snapshot files: 116' in integrity, 'source-integrity.txt records 116-file MATCH')

    dockerfile = (TASK / 'environment' / 'Dockerfile').read_text(encoding='utf-8')
    req = (TASK / 'environment' / 'requirements-test.txt').read_text(encoding='utf-8')
    ok = 'python:3.11.9-slim-bookworm@sha256:' in dockerfile and 'MarkupSafe==2.1.5' in req and 'pytest==7.1.2' in req and 'flake8==6.1.0' in req
    check('C8', ok, 'Dockerfile base pinned by digest; test dependencies pinned')

    print('RESULT', 'PASS' if not failures else 'FAIL ' + ','.join(failures))
    return 0 if not failures else 1

if __name__ == '__main__':
    raise SystemExit(main())
