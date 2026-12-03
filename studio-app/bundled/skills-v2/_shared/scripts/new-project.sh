#!/usr/bin/env bash
# Dùng: bash skills-v2/_shared/scripts/new-project.sh <skill> <slug> [--theme=<tên>] [thư-mục-editkit]
#   --theme=list  : liệt kê màu của skill (nếu skill có thư mục themes/)
# Mã nguồn dự án: <OUTPUT>/<slug>/  (mặc định <ROOT>/output/<slug>; app truyền --dest theo OUTPUT ở header)
# Video xuất ra : <ROOT>/output/   (cùng cấp với repo vidskill, không nằm trong editkit)
set -euo pipefail
THEME=""; DEST=""; ARGS=()
for a in "$@"; do case "$a" in --theme=*) THEME="${a#--theme=}";; --dest=*) DEST="${a#--dest=}";; *) ARGS+=("$a");; esac; done
SKILL="${ARGS[0]:?thiếu tên skill}"; SLUG="${ARGS[1]:-}"
HERE="$(cd "$(dirname "$0")/../.." && pwd)"          # skills-v2
REPO="$(cd "$HERE/.." && pwd)"                        # vidskill
KIT="${ARGS[2]:-}"
if [ -z "$KIT" ]; then
  # editkit (bundled/runtime) truoc; herk-edit-kit chi la fallback bo cuc dev cu.
  for cand in "$REPO/../editkit" "$REPO/editkit" "$REPO/../herk-edit-kit"; do
    if [ -f "$cand/examples/starter/meta.json" ]; then KIT="$cand"; break; fi
  done
  KIT="${KIT:-$REPO/../editkit}"
fi
if [ -n "${VIDSKILL_PROJECT_DEST:-}" ]; then DEST="$VIDSKILL_PROJECT_DEST"; fi
if [ -n "${VIDSKILL_ROOT:-}" ]; then OUT="$VIDSKILL_ROOT/output"; fi
OUT="$REPO/../output"

if [ "$THEME" = "list" ]; then
  ls "$HERE/$SKILL/themes" 2>/dev/null | sed 's/\.css$//' || true; exit 0
fi
[ -n "$SLUG" ] || { echo "thiếu slug"; exit 1; }
[ -f "$HERE/$SKILL/template/index.html" ] || [ -f "$HERE/$SKILL/template/storyboard.json" ] || [ -f "$HERE/$SKILL/template/INPUT.md" ] || { echo "Không có template cho $SKILL"; exit 1; }
DEST="${DEST:-$OUT/$SLUG}"
[ ! -e "$DEST" ] || { echo "$DEST đã tồn tại"; exit 1; }

mkdir -p "$DEST/assets/fonts" "$OUT"
[ -f "$HERE/$SKILL/template/index.html" ] && cp "$HERE/$SKILL/template/index.html" "$DEST/index.html"
[ -f "$HERE/$SKILL/template/storyboard.json" ] && cp "$HERE/$SKILL/template/storyboard.json" "$DEST/storyboard.json"
if [ -f "$HERE/$SKILL/template/INPUT.md" ]; then cp "$HERE/$SKILL/template/INPUT.md" "$DEST/INPUT.md"; mkdir -p "$DEST/assets/img"; fi
cp "$HERE/_shared/gsap.min.js" "$DEST/assets/"
cp "$HERE"/_shared/fonts/*.ttf "$DEST/assets/fonts/"
cp "$HERE"/_shared/audio/*.wav "$DEST/assets/"
cp "$KIT/examples/starter/meta.json" "$KIT/examples/starter/hyperframes.json" "$DEST/"
# danh sách ảnh/bản đồ mẫu của template: sửa query/pins rồi chạy fetch_assets.py
[ -f "$HERE/$SKILL/template/assets.json" ] && cp "$HERE/$SKILL/template/assets.json" "$DEST/assets.json"

if [ -n "$THEME" ]; then
  F="$HERE/$SKILL/themes/$THEME.css"
  [ -f "$F" ] || { echo "Không có màu '$THEME' cho $SKILL. Có: $(ls "$HERE/$SKILL/themes" 2>/dev/null | sed 's/\.css$//' | tr '\n' ' ')"; rm -rf "$DEST"; exit 1; }
  awk -v css="$(cat "$F")" '{sub(/<\/head>/, "<style id=\"theme\">" css "</style></head>")}1' "$DEST/index.html" > "$DEST/index.tmp" && mv "$DEST/index.tmp" "$DEST/index.html"
  echo "Đã áp dụng màu: $THEME"
fi

echo "Đã tạo $DEST"
echo "Lint  : cd \"$KIT\" && npx hyperframes lint \\"$DEST\\""
echo "Render: cd \"$KIT\" && npx hyperframes render \\"$DEST\\" --output \"$OUT/$SLUG/$SLUG.mp4\""
