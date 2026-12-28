#!/usr/bin/env python3
"""Apply each mutant to a copy of the reference tree and run the hidden tests.

Usage: python run_mutants.py --reference <fixed repo> --hidden <test_security.py>
"""
from __future__ import annotations
import argparse, json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MUTANTS = json.loads((HERE / "mutants.json").read_text(encoding="utf-8"))

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", required=True)
    ap.add_argument("--hidden", required=True)
    ap.add_argument("--json", default=str(HERE / "mutation-report.json"))
    ap.add_argument("--log-dir", default=str(HERE / "logs"))
    args = ap.parse_args()
    ref = Path(args.reference).resolve()
    hidden = Path(args.hidden).resolve()
    log_dir = Path(args.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory(prefix="jinja-mutants-") as td:
        for m in MUTANTS:
            work = Path(td) / m["id"]
            shutil.copytree(ref, work, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
            target = work / m["file"]
            text = target.read_text(encoding="utf-8")
            for rep in m["replacements"]:
                if rep["old"] not in text:
                    raise SystemExit(f"{m['id']}: replacement target not found in {m['file']}")
                text = text.replace(rep["old"], rep["new"], 1)
            target.write_text(text, encoding="utf-8")
            env = __import__("os").environ.copy()
            env["PYTHONPATH"] = str(work / "src")
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=no", "-c", str(hidden.parent / "pytest.ini"), str(hidden)],
                cwd=str(work), env=env, text=True, capture_output=True, timeout=300,
            )
            out = (proc.stdout or "") + (proc.stderr or "")
            killed = proc.returncode != 0
            (log_dir / f"{m['id']}.log").write_text(out, encoding="utf-8")
            results.append({"id": m["id"], "description": m["description"], "file": m["file"], "killed": killed, "exit_code": proc.returncode, "summary": out.strip().splitlines()[-1] if out.strip() else ""})
            print(f"{m['id']} {'KILLED' if killed else 'SURVIVED'} rc={proc.returncode}")
    report = {"total": len(results), "killed": sum(1 for r in results if r["killed"]), "surviving": [r["id"] for r in results if not r["killed"]], "mutants": results}
    Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("total", "killed", "surviving")}))
    return 0 if report["killed"] == report["total"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
