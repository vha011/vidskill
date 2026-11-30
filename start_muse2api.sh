#!/usr/bin/env bash
# Bật muse2api + mở Dashboard (macOS / Linux)
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MUSE_DIR="$(cd "$REPO_DIR/.." && pwd)/muse2api"
PY="$MUSE_DIR/.venv/bin/python"

if [ ! -x "$PY" ]; then
    echo "[LỖI] Chưa cài muse2api tại $MUSE_DIR. Chạy ./install_all.sh trước!" >&2
    exit 1
fi

URL="http://127.0.0.1:18610/dashboard"
echo "Đang khởi động muse2api tại $URL ..."
if command -v open >/dev/null 2>&1; then
    (sleep 2 && open "$URL") &
elif command -v xdg-open >/dev/null 2>&1; then
    (sleep 2 && xdg-open "$URL") &
fi

cd "$MUSE_DIR"
exec "$PY" -m muse2api
