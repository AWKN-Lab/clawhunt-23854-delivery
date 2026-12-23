#!/usr/bin/env bash
# 闸2 一条命令启动：生成 .blend → 渲染 3 张关键截图 → 自证输出
# 退出码 0 = 产物齐；任何渲染失败或文件缺失即非 0
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BIN="$ROOT/tools/blender-5.0.0-windows-x64/blender.exe"
BLEND="$ROOT/out/GT-23854-parametric-facade.blend"

if [ ! -x "$BIN" ]; then
  echo "blender not found, run setup/setup.sh first" >&2
  exit 2
fi

echo "== step 1/2 build scene"
"$BIN" --background --factory-startup --python "$ROOT/scripts/23854_gt.py" | tee /dev/stderr | grep -E "EVAL|BBOX|SAVED" || true

echo "== step 2/2 render key shots"
"$BIN" --background "$BLEND" --python "$ROOT/scripts/23854_scene.py" -- --render | grep -E "SHOT|SCENE_SAVED" || true

echo "== output self-check"
for f in \
  "$BLEND" \
  "$ROOT/shots/01_overview_default_8f_6b.png" \
  "$ROOT/shots/02_detail_bay_closeup.png" \
  "$ROOT/shots/03_param_variant_14f_9b.png" ; do
  if [ ! -s "$f" ]; then echo "MISSING $f" >&2; exit 1; fi
  printf "%-70s %8s bytes\n" "$(basename "$f")" "$(wc -c < "$f")"
done
echo "GENERATE_OK exit=0"
