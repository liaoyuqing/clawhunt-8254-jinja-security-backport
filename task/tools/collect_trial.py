#!/usr/bin/env python3
"""Collect a stopped trial workspace: diff, hidden tests, rubric grade, JSON."""
from __future__ import annotations
import argparse, difflib, hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

def files(root: Path):
    out = {}
    for p in root.rglob('*'):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if any(part in {'.git', '__pycache__', '.pytest_cache', '.mypy_cache'} for part in rel.split('/')):
            continue
        if rel.endswith(('.pyc', '.pyo')):
            continue
        out[rel] = p
    return out

def text(p: Path):
    b = p.read_bytes()
    if b'\x00' in b:
        return None
    try:
        return b.decode('utf-8').replace('\r\n', '\n')
    except UnicodeDecodeError:
        return None

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True)
    ap.add_argument('--baseline', required=True)
    ap.add_argument('--candidate', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--hidden', required=True)
    ap.add_argument('--grade', required=True)
    ap.add_argument('--python', required=True)
    ap.add_argument('--model', default='opencode2738215720/deepseek-v4.1-flash')
    ap.add_argument('--started', default='')
    args = ap.parse_args()
    base = Path(args.baseline).resolve(); cand = Path(args.candidate).resolve(); out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    bf, cf = files(base), files(cand)
    added = sorted(set(cf) - set(bf)); deleted = sorted(set(bf) - set(cf))
    changed = []
    diff_lines = []
    for rel in sorted(set(bf) & set(cf)):
        if bf[rel].read_bytes() != cf[rel].read_bytes():
            changed.append(rel)
    for rel in sorted(set(bf) & set(cf)):
        if rel not in changed:
            continue
        bt, ct = text(bf[rel]), text(cf[rel])
        if bt is None or ct is None:
            continue
        diff_lines.extend(difflib.unified_diff(bt.splitlines(True), ct.splitlines(True), fromfile='a/' + rel, tofile='b/' + rel))
    for rel in added:
        ct = text(cf[rel])
        if ct is None:
            continue
        diff_lines.extend(difflib.unified_diff([], ct.splitlines(True), fromfile='/dev/null', tofile='b/' + rel))
    (out / 'diff.patch').write_bytes(''.join(diff_lines).encode('utf-8'))
    (out / 'changed-files.txt').write_bytes((''.join(('M ' + r + '\n') for r in changed) + ''.join(('A ' + r + '\n') for r in added) + ''.join(('D ' + r + '\n') for r in deleted)).encode('utf-8'))
    notes = Path(args.candidate).resolve().parent / 'TRIAL_NOTES.md'
    if notes.exists():
        shutil.copy2(notes, out / 'trial-notes.md')
    prompt = Path(args.candidate).resolve().parent / 'prompt.md'
    if prompt.exists():
        shutil.copy2(prompt, out / 'prompt.md')
    env = os.environ.copy(); env['PYTHONPATH'] = str(cand / 'src'); env['PYTHONDONTWRITEBYTECODE'] = '1'
    hidden = subprocess.run([args.python, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-c', str(Path(args.hidden).resolve().parent / 'pytest.ini'), str(Path(args.hidden).resolve())], cwd=str(out), env=env, text=True, capture_output=True, timeout=600)
    (out / 'hidden-tests.log').write_bytes(((hidden.stdout or '') + (hidden.stderr or '')).encode('utf-8'))
    g = subprocess.run([args.python, args.grade, '--candidate', str(cand), '--name', args.run, '--json', str(out / 'grade.json')], text=True, capture_output=True, timeout=900)
    (out / 'grade.log').write_bytes(((g.stdout or '') + (g.stderr or '')).encode('utf-8'))
    gd = json.loads((out / 'grade.json').read_text(encoding='utf-8')) if (out / 'grade.json').exists() else {}
    data = {
        'run': args.run,
        'model': args.model,
        'provider': 'opencode2738215720',
        'modelDisclosure': 'Only subagent model route exposed by this DSH runtime; not a designated flagship.',
        'isolation': 'Clean copy of task/environment/app + instruction.md only; no hidden tests, solution, or network in the workspace; prompt forbids reading outside the run directory.',
        'startedAtApprox': args.started or time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime((Path(args.candidate).parent).stat().st_ctime)),
        'collectedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'changedFiles': {'modified': changed, 'added': added, 'deleted': deleted},
        'hiddenTests': {'exitCode': hidden.returncode, 'tail': ((hidden.stdout or '') + (hidden.stderr or '')).strip().splitlines()[-6:]},
        'grade': {
            'total': gd.get('total'),
            'scores': gd.get('scores'),
            'blocking': gd.get('blocking'),
            'passed': gd.get('passed'),
            'hidden': {k: v for k, v in gd.get('hidden', {}).items() if k not in {'cases', 'tail'}},
            'baseline': {k: v for k, v in gd.get('baseline_tests', {}).items() if k not in {'cases', 'tail'}},
            'redgreen': len(gd.get('redgreen_tests', [])),
        },
        'artifacts': ['diff.patch', 'changed-files.txt', 'trial-notes.md', 'hidden-tests.log', 'grade.log', 'grade.json'],
    }
    (out / 'trial.json').write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode('utf-8'))
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
