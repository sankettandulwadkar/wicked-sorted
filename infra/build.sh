#!/usr/bin/env bash
# Builds the Lambda package (Linux ARM wheels) and the web app.
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"
OUT="build/lambda"

rm -rf "$OUT" && mkdir -p "$OUT"
# Only the locked versions, and nothing they'd pull in on their own (--no-deps).
"$ROOT/.venv/bin/pip" install --quiet --no-deps -r "$ROOT/backend/requirements-lock.txt" \
  --platform manylinux2014_aarch64 --implementation cp --python-version 3.12 \
  --only-binary=:all: --target "$OUT"
cp -R "$ROOT/backend/wicked_sorted" "$ROOT/backend/rules" "$OUT/"
find "$OUT" -name "__pycache__" -type d -prune -exec rm -rf {} +

(cd "$ROOT/app" && npm ci --no-audit --no-fund && npm run build)
# The Lambda serves the web app itself while CloudFront is off.
cp -R "$ROOT/app/dist" "$OUT/web"
