#!/usr/bin/env bash
set -uo pipefail

mkdir -p /logs/verifier || true
TMP_DIR="$(mktemp -d)"
cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

# Use the candidate's jinja2 package, but do not execute anything else
# that the candidate may have placed in /app/src.
cp -R /app/src/jinja2 "$TMP_DIR/jinja2"
cd /app
PYTHONPATH="$TMP_DIR" PYTHONDONTWRITEBYTECODE=1 python -m pytest \
  -q -p no:cacheprovider -c /tests/pytest.ini /tests/test_security.py
rc=$?

if [ "$rc" -eq 0 ]; then
  echo 1.0 > /logs/verifier/reward.txt
else
  echo 0.0 > /logs/verifier/reward.txt
fi
exit "$rc"
