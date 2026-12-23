#!/usr/bin/env bash
# 闸5 结构断言：打开 .blend 跑 8 项 CHECK，透传退出码
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
for c in "${BLENDER_CACHE:-$ROOT/../../tools}" "$ROOT/../tools" "$ROOT/tools"; do
  if [ -x "$c/blender-5.0.0-windows-x64/blender.exe" ]; then BIN="$c/blender-5.0.0-windows-x64/blender.exe"; break; fi
done
[ -n "${BIN:-}" ] || { echo "blender not found, run setup/setup.sh" >&2; exit 2; }
"$BIN" --background "$ROOT/out/GT-23854-parametric-facade.blend" --python "$ROOT/run/verify.py" 2>&1 | grep -E "CHECK|VERIFY_SUMMARY"
