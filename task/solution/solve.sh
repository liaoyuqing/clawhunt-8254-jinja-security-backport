#!/usr/bin/env bash
set -euo pipefail

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="${APP_DIR:-/app}"

cp -f "$SOLUTION_DIR/files/src/jinja2/filters.py" "$APP_DIR/src/jinja2/filters.py"
cp -f "$SOLUTION_DIR/files/src/jinja2/sandbox.py" "$APP_DIR/src/jinja2/sandbox.py"
cp -f "$SOLUTION_DIR/files/src/jinja2/compiler.py" "$APP_DIR/src/jinja2/compiler.py"
cp -f "$SOLUTION_DIR/files/tests/test_security_regressions.py" "$APP_DIR/tests/test_security_regressions.py"

cd "$APP_DIR"
export PYTHONPATH="$APP_DIR/src"
python -m pytest -q -p no:cacheprovider
