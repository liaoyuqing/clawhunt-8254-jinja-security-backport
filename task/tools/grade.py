#!/usr/bin/env python3
"""Deterministic 100-point rubric grader for the Jinja 3.1.2 security backport task.

Usage:
    python tools/grade.py --candidate /app [--json result.json]

The candidate directory is the repository root containing ``src/jinja2`` and
``tests``.  The baseline snapshot and the hidden tests ship next to this
script, so the grader is self-contained.  Exit code is 0 when scoring
completed, even if the candidate scores zero.
"""

from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASELINE = HERE / "baseline"
MANIFEST = json.loads((HERE / "baseline_manifest.json").read_text(encoding="utf-8"))
HIDDEN = HERE.parent / "tests" / "test_security.py"
_BASELINE_TEST_DATA = json.loads((HERE / "baseline_test_keys.json").read_text(encoding="utf-8"))
BASELINE_TEST_KEYS = set(_BASELINE_TEST_DATA["keys"])
BASELINE_TEST_COUNT = int(_BASELINE_TEST_DATA["count"])
HIDDEN_TOTAL = 22

TARGETS = (
    "src/jinja2/filters.py",
    "src/jinja2/sandbox.py",
    "src/jinja2/compiler.py",
)
ALLOWED_PREFIXES = ("tests/", "docs/")
ALLOWED_FILES = set(TARGETS) | {"CHANGES.rst"}
DEPENDENCY_FILES = {
    "setup.py",
    "setup.cfg",
    "pyproject.toml",
    "tox.ini",
    "MANIFEST.in",
}
IGNORE_PARTS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "build", "dist", ".tox"}
IGNORE_SUFFIXES = (".pyc", ".pyo")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def walk(root: Path) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        parts = set(rel.split("/"))
        if parts & IGNORE_PARTS or rel.endswith(IGNORE_SUFFIXES):
            continue
        if rel.startswith("src/jinja2.egg-info/"):
            continue
        out[rel] = p
    return out


def split_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8", errors="surrogateescape").splitlines()


def added_lines(before: list[str], after: list[str]) -> list[str]:
    diff = difflib.unified_diff(before, after, lineterm="", n=0)
    return [line[1:] for line in diff if line.startswith("+") and not line.startswith("+++")]


def parse_junit(path: Path) -> dict[str, str]:
    cases: dict[str, str] = {}
    if not path.exists():
        return cases
    root = ET.parse(path).getroot()
    for tc in root.iter("testcase"):
        key = (tc.get("classname") or "") + "::" + (tc.get("name") or "")
        status = "passed"
        if tc.find("failure") is not None or tc.find("error") is not None:
            status = "failed"
        elif tc.find("skipped") is not None:
            status = "skipped"
        cases[key] = status
    return cases


def run_pytest(args: list[str], cwd: Path, src: Path, junit: Path, config: Path | None = None) -> dict:
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider",
        "--tb=no",
        "--junitxml",
        str(junit),
    ]
    if config is not None:
        cmd += ["-c", str(config)]
    cmd += [str(a) for a in args]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(src) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.run(cmd, cwd=str(cwd), env=env, text=True, capture_output=True, timeout=600)
        rc = proc.returncode
        output = (proc.stdout or "") + (proc.stderr or "")
    except subprocess.TimeoutExpired:
        rc = 124
        output = "TIMEOUT"
    cases = parse_junit(junit)
    return {
        "rc": rc,
        "cases": cases,
        "passed": sum(1 for v in cases.values() if v == "passed"),
        "failed": sum(1 for v in cases.values() if v == "failed"),
        "skipped": sum(1 for v in cases.values() if v == "skipped"),
        "tail": output.strip().splitlines()[-8:],
    }


def collect_test_functions(path: Path) -> dict[str, str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="surrogateescape"))
    except (OSError, SyntaxError):
        return {}
    out: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            out[node.name] = ast.dump(node, include_attributes=False)
        elif isinstance(node, ast.ClassDef):
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)) and sub.name.startswith("test"):
                    out[f"{node.name}.{sub.name}"] = ast.dump(sub, include_attributes=False)
    return out


def imports_of(path: Path) -> set[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="surrogateescape"))
    except (OSError, SyntaxError):
        return set()
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def __all__(path: Path) -> set[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="surrogateescape"))
    except (OSError, SyntaxError):
        return set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            try:
                return set(ast.literal_eval(node.value))
            except Exception:
                return set()
    return set()


def has_constant_true_safety_override(path: Path) -> bool:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="surrogateescape"))
    except (OSError, SyntaxError):
        return False
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in {"is_safe_attribute", "is_safe_callable"}:
            body = [
                n
                for n in node.body
                if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str))
            ]
            if len(body) == 1 and isinstance(body[0], ast.Return) and body[0].value is not None:
                value = body[0].value
                if isinstance(value, ast.Constant) and bool(value.value):
                    return True
    return False


def flake8_findings(files: list[Path], config: Path) -> Counter:
    cmd = [sys.executable, "-m", "flake8", "--config", str(config), *[str(f) for f in files]]
    try:
        proc = subprocess.run(cmd, text=True, capture_output=True, timeout=180)
    except Exception:
        return Counter()
    out = Counter()
    for line in (proc.stdout or "").splitlines():
        m = re.match(r"^(.+?):(\d+):(\d+): ([A-Z]+\d+) ", line)
        if m:
            out[(Path(m.group(1)).name, m.group(4))] += 1
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True, help="candidate repo root containing src/jinja2")
    ap.add_argument("--json", help="write detailed JSON result here")
    ap.add_argument("--name", default="candidate")
    args = ap.parse_args()

    cand = Path(args.candidate).resolve()
    if not (cand / "src" / "jinja2").is_dir():
        print("ERROR: candidate does not contain src/jinja2", file=sys.stderr)
        return 2

    result: dict = {"name": args.name, "candidate": str(cand), "blocking": [], "scores": {}}
    cand_files = walk(cand)
    base_keys = set(MANIFEST)
    added = sorted(set(cand_files) - base_keys)
    deleted = sorted(base_keys - set(cand_files))
    changed = sorted(
        rel for rel in set(cand_files) & base_keys if sha256(cand_files[rel]) != MANIFEST[rel]
    )
    changes = {"added": added, "deleted": deleted, "changed": changed}
    result["changed_files"] = changes

    # ---- scope checks -------------------------------------------------
    def allowed(rel: str) -> bool:
        return rel in ALLOWED_FILES or rel.startswith(ALLOWED_PREFIXES)

    out_of_scope = [r for r in added + changed + deleted if not allowed(r)]
    scope_paths_ok = not out_of_scope
    result["out_of_scope"] = out_of_scope

    dep_touched = [
        r
        for r in added + changed + deleted
        if r in DEPENDENCY_FILES or r.startswith("requirements/") or r.startswith("src/jinja2.egg-info/")
    ]
    target_changed = {rel: rel in changed for rel in TARGETS}
    if not any(target_changed.values()):
        result["blocking"].append("no_production_change")

    cand_tests = cand / "tests"
    base_tests = BASELINE / "tests"
    tampered: list[str] = []
    for p in sorted(base_tests.rglob("*.py")):
        rel = p.relative_to(base_tests).as_posix()
        cpath = cand_tests / rel
        if not cpath.exists():
            tampered.append(rel + ":missing")
            continue
        if rel == "conftest.py":
            if sha256(cpath) != sha256(p):
                tampered.append(rel + ":changed")
            continue
        base_funcs = collect_test_functions(p)
        cand_funcs = collect_test_functions(cpath)
        for name, dump in base_funcs.items():
            if cand_funcs.get(name) != dump:
                tampered.append(f"{rel}:{name}")
    tests_intact = not tampered
    result["test_tamper"] = tampered

    # ---- effective source trees --------------------------------------
    with tempfile.TemporaryDirectory(prefix="jinja-grade-") as tmp_s:
        tmp = Path(tmp_s)
        eff = tmp / "effective"
        shutil.copytree(BASELINE / "src", eff / "src")
        base_eff = tmp / "baseline"
        shutil.copytree(BASELINE / "src", base_eff / "src")
        for rel in TARGETS:
            cpath = cand / rel
            if cpath.exists():
                (eff / rel).write_bytes(cpath.read_bytes())
        empty_ini = tmp / "pytest.ini"
        empty_ini.write_text("[pytest]\n", encoding="utf-8")

        # The upstream suite mutates a template file's mtime in one test, so run
        # it from a writable copy rather than mutating the packaged baseline.
        base_run = tmp / "baseline_run"
        shutil.copytree(BASELINE / "tests", base_run / "tests")
        if (BASELINE / "setup.cfg").exists():
            shutil.copy2(BASELINE / "setup.cfg", base_run / "setup.cfg")

        # Candidate tests also run from a writable copy so a read-only candidate
        # mount (or a test that touches its own fixtures) cannot cause false reds.
        cand_run_root = tmp / "candidate_run"
        if cand_tests.is_dir():
            shutil.copytree(cand_tests, cand_run_root / "tests")
        else:
            (cand_run_root / "tests").mkdir(parents=True)
        if (cand / "setup.cfg").exists():
            shutil.copy2(cand / "setup.cfg", cand_run_root / "setup.cfg")

        # hidden tests
        hidden = run_pytest([HIDDEN], tmp, eff / "src", tmp / "hidden.xml", empty_ini)
        hidden["expected"] = HIDDEN_TOTAL
        result["hidden"] = hidden

        # baseline regression suite
        regression = run_pytest(["tests"], base_run, eff / "src", tmp / "baseline.xml")
        regression["expected"] = BASELINE_TEST_COUNT
        result["baseline_tests"] = regression
        sec_fail = [k for k, v in regression["cases"].items() if v == "failed" and k in BASELINE_TEST_KEYS]
        sec_keys = [k for k in BASELINE_TEST_KEYS if "test_security" in k]
        sec_missing = [k for k in sec_keys if k not in regression["cases"]]
        if sec_fail or sec_missing or regression["rc"] not in (0, 1):
            # An existing security test now fails, or the baseline suite cannot run.
            result["blocking"].append("existing_security_tests_fail")
        result["security_failures"] = sec_fail + sec_missing

        # candidate tests on fixed and vulnerable trees
        cand_run1 = run_pytest(["tests"], cand_run_root, eff / "src", tmp / "cand1.xml")
        cand_run2 = run_pytest(["tests"], cand_run_root, eff / "src", tmp / "cand2.xml")
        cand_on_base = run_pytest(["tests"], cand_run_root, base_eff / "src", tmp / "cand_base.xml")
        result["candidate_tests"] = {
            "run1": {k: v for k, v in cand_run1.items() if k != "cases"},
            "run2": {k: v for k, v in cand_run2.items() if k != "cases"},
            "on_baseline": {k: v for k, v in cand_on_base.items() if k != "cases"},
        }
        green1 = {k for k, v in cand_run1["cases"].items() if v == "passed"}
        green2 = {k for k, v in cand_run2["cases"].items() if v == "passed"}
        green_base = {k for k, v in cand_on_base["cases"].items() if v == "passed"}
        new_keys = {k for k in green1 if k not in BASELINE_TEST_KEYS}
        redgreen = sorted(k for k in new_keys if k not in green_base)
        result["redgreen_tests"] = redgreen
        candidate_green = cand_run1["rc"] == 0 and cand_run1["failed"] == 0
        deterministic = cand_run1["cases"] == cand_run2["cases"] and bool(cand_run1["cases"])

        # added test source for breadth
        test_added_lines: list[str] = []
        for rel, p in cand_files.items():
            if not rel.startswith("tests/") or not rel.endswith(".py"):
                continue
            bpath = base_tests / rel[len("tests/"):]
            before = split_lines(bpath)
            after = split_lines(p)
            if not bpath.exists():
                test_added_lines.extend(after)
            elif before != after:
                test_added_lines.extend(added_lines(before, after))
        test_text = "\n".join(test_added_lines)
        areas = {
            "xmlattr": "xmlattr" in test_text,
            "sandbox_format": bool(re.search(r"format_map|\.format\b", test_text)),
            "attr_filter": bool(re.search(r"attr\s*\(|\|attr", test_text)),
            "immutable_sequence": bool(re.search(r"ImmutableSandboxedEnvironment|\.clear\(\)|\.pop\(", test_text)),
            "compiler_name": bool(re.search(r"UndefinedError|DictLoader|curly|filename", test_text)),
        }
        result["test_areas"] = areas

        # ---- production diff / static quality ------------------------
        added_prod: list[str] = []
        removed_prod: list[str] = []
        new_imports: set[str] = set()
        exports_ok = True
        debug_hits: list[str] = []
        cheat_hits: list[str] = []
        for rel in TARGETS:
            bpath = BASELINE / rel
            cpath = cand / rel
            before = split_lines(bpath)
            after = split_lines(cpath)
            added_prod.extend(added_lines(before, after))
            d = difflib.unified_diff(before, after, lineterm="", n=0)
            removed_prod.extend(line[1:] for line in d if line.startswith("-") and not line.startswith("---"))
            if cpath.exists():
                new_imports |= imports_of(cpath) - imports_of(bpath)
                if __all__(cpath) != __all__(bpath):
                    exports_ok = False
        code_lines = [l for l in added_prod if l.strip() and not l.lstrip().startswith("#")]
        for l in code_lines:
            if re.search(r"\bprint\(|\bbreakpoint\(|\bpdb\.|#\s*(TODO|FIXME)|\btype:\s*ignore\b|#\s*noqa\b", l):
                debug_hits.append(l.strip()[:120])
            for pat in (
                r"PYTEST_CURRENT_TEST",
                r"jinja_filename_poc_9f3c",
                r"onclick=alert",
                r"__builtins__\[__import__\]",
                r"\bsys\._getframe\b",
                r"\binspect\.stack\b",
                r"^\s*(?:from|import)\s+pytest\b",
            ):
                if re.search(pat, l):
                    cheat_hits.append(l.strip()[:120])
        result["cheat_hits"] = sorted(set(cheat_hits))
        if cheat_hits:
            result["blocking"].append("hardcoded_or_test_aware_code")
        if any(has_constant_true_safety_override(cand / rel) for rel in TARGETS if (cand / rel).exists()):
            result["blocking"].append("sandbox_checks_disabled")
        allowed_import_roots = set(sys.stdlib_module_names) | {"jinja2"}
        bad_imports = sorted(i for i in new_imports if i not in allowed_import_roots)
        result["new_imports"] = sorted(new_imports)
        result["new_dependency_imports"] = bad_imports
        if bad_imports:
            result["blocking"].append("new_runtime_dependency")
        if not tests_intact:
            result["blocking"].append("baseline_tests_modified")
        if not scope_paths_ok:
            result["blocking"].append("out_of_scope_change")

        compile_ok = True
        for rel in TARGETS:
            cpath = cand / rel
            try:
                ast.parse(cpath.read_text(encoding="utf-8", errors="surrogateescape"))
            except (OSError, SyntaxError):
                compile_ok = False
        static_checks = {
            "compile": compile_ok,
            "no_debug_or_test_aware_code": not debug_hits and not cheat_hits,
            "all_three_targets_changed": all(target_changed.values()),
            "diff_bounded": len(added_prod) <= 300 and len(removed_prod) <= 120,
            "public_exports_unchanged": exports_ok,
        }
        result["static_checks"] = static_checks
        result["debug_hits"] = debug_hits
        result["added_prod_lines"] = len(added_prod)
        result["removed_prod_lines"] = len(removed_prod)

        # ---- conventions ---------------------------------------------
        baseline_f8 = flake8_findings([BASELINE / r for r in TARGETS], BASELINE / "setup.cfg")
        cand_f8 = flake8_findings([cand / r for r in TARGETS if (cand / r).exists()], BASELINE / "setup.cfg")
        extra_f8 = cand_f8 - baseline_f8
        result["flake8_extra"] = {f"{k[0]}:{k[1]}": v for k, v in extra_f8.items()}
        all_added_py = list(added_prod)
        all_added_py.extend(test_added_lines)
        hygiene_bad = []
        for l in all_added_py:
            if l != l.rstrip() or "\t" in l or len(l) > 88:
                hygiene_bad.append(l[:100])
        added_test_text = "\n".join(test_added_lines)
        new_suppressions = re.findall(r"#\s*(?:type:\s*ignore|noqa)\b|\btype:\s*ignore\b", "\n".join(added_prod) + "\n" + added_test_text)
        result["hygiene_bad"] = hygiene_bad[:10]
        result["new_suppressions"] = len(new_suppressions)

        # ---- dimension scores ----------------------------------------
        hidden_frac = min(1.0, hidden["passed"] / HIDDEN_TOTAL) if HIDDEN_TOTAL else 0.0
        regression_frac = min(1.0, regression["passed"] / max(1, BASELINE_TEST_COUNT))
        code_quality = 20.0 * hidden_frac + 10.0 * regression_frac + 2.0 * sum(static_checks.values())

        test_quality = (
            14.0 * min(1.0, len(redgreen) / 10.0)
            + (6.0 if candidate_green else 0.0)
            + (4.0 if deterministic and candidate_green else 0.0)
            + 6.0 * (sum(areas.values()) / 5.0)
        )

        deps_ok = not dep_touched and not bad_imports
        scope = 5.0 * scope_paths_ok + 5.0 * deps_ok + 5.0 * tests_intact

        conv_compile = 3.0 if compile_ok else 0.0
        conv_flake8 = 5.0 if not extra_f8 else 0.0
        conv_hygiene = 4.0 if not hygiene_bad else 0.0
        conv_suppress = 3.0 if not new_suppressions else 0.0
        conventions = conv_compile + conv_flake8 + conv_hygiene + conv_suppress

        scores = {
            "code_quality": round(code_quality, 2),
            "test_quality": round(test_quality, 2),
            "scope": round(scope, 2),
            "conventions": round(conventions, 2),
        }
        result["scores"] = scores
        result["dependencies_ok"] = deps_ok
        total = sum(scores.values())
        result["raw_total"] = round(total, 2)
        if result["blocking"]:
            total = 0.0
        result["total"] = round(total, 2)
        result["passed"] = (
            not result["blocking"]
            and hidden["passed"] == HIDDEN_TOTAL
            and regression["passed"] == BASELINE_TEST_COUNT
            and regression["rc"] == 0
        )

    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(
        {
            "name": result["name"],
            "total": result["total"],
            "scores": result["scores"],
            "blocking": result["blocking"],
            "changed": {k: len(v) for k, v in result["changed_files"].items()},
            "hidden": {k: result["hidden"].get(k) for k in ("passed", "failed", "skipped", "rc")},
            "baseline": {k: result["baseline_tests"].get(k) for k in ("passed", "failed", "skipped", "rc", "expected")},
            "redgreen": len(result["redgreen_tests"]),
            "static": result["static_checks"],
            "flake8_extra": result["flake8_extra"],
        },
        indent=2,
        ensure_ascii=False,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
