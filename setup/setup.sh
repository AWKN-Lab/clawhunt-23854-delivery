#!/usr/bin/env bash
# 闸1 干净环境安装：Blender 5.0.0（校验 sha256）→ 解压 → 版本自证
# 退出码 0 = 环境就绪；任何一步失败即非 0
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VER="5.0.0"
ZIP="blender-${VER}-windows-x64.zip"
SHA="14d491b6e491c35950b89bac8caa4ab7115596cc056775f427806d3ea2eac698"
MIRROR="https://mirrors.tuna.tsinghua.edu.cn/blender/release/Blender5.0/${ZIP}"
UPSTREAM="https://download.blender.org/release/Blender5.0/${ZIP}"
# 已安装则复用（项目级缓存 -> 本地 tools 目录）；都不存在才下载
for c in "${BLENDER_CACHE:-$ROOT/../../tools}" "$ROOT/../tools" "$ROOT/tools"; do
  if [ -x "$c/blender-${VER}-windows-x64/blender.exe" ]; then DEST="$c"; break; fi
done
DEST="${DEST:-$ROOT/tools}"
BIN="$DEST/blender-${VER}-windows-x64/blender.exe"

mkdir -p "$DEST"
echo "== step 1/3 download Blender $VER"
if [ ! -f "$BIN" ]; then
  if [ ! -f "$DEST/$ZIP" ]; then
    curl -L --retry 3 --retry-delay 3 -o "$DEST/$ZIP" "$MIRROR" || curl -L --retry 3 -o "$DEST/$ZIP" "$UPSTREAM"
  fi
  echo "== step 2/3 verify sha256"
  echo "$SHA  $DEST/$ZIP" | sha256sum -c -
  echo "== step 3/3 extract"
  python -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$DEST/$ZIP" "$DEST"
else
  echo "== blender already present, skip download"
fi

echo "== version self-check"
"$BIN" --background --version | head -1
echo "SETUP_OK exit=0"
