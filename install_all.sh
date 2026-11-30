#!/usr/bin/env bash
# Wrapper macOS / Linux cho install_all.py (tach rieng voi setup_all.bat cu)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

find_python() {
    for bin in python3 python; do
        if command -v "$bin" >/dev/null 2>&1; then
            if "$bin" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
                echo "$bin"
                return 0
            fi
        fi
    done
    return 1
}

PY_BIN="$(find_python || true)"

if [ -z "$PY_BIN" ]; then
    OS="$(uname -s)"
    echo "[INFO] Chưa có Python >= 3.10, đang thử tự cài..."
    if [ "$OS" = "Darwin" ] && command -v brew >/dev/null 2>&1; then
        brew install python@3.12
    elif command -v apt-get >/dev/null 2>&1; then
        sudo apt-get update -y && sudo apt-get install -y python3 python3-venv python3-pip
    elif command -v dnf >/dev/null 2>&1; then
        sudo dnf install -y python3 python3-pip
    elif command -v pacman >/dev/null 2>&1; then
        sudo pacman -Sy --noconfirm python python-pip
    fi
    PY_BIN="$(find_python || true)"
fi

if [ -z "$PY_BIN" ]; then
    echo "[LỖI] Không tìm thấy Python >= 3.10. Hãy cài Python 3.10-3.12 rồi chạy lại." >&2
    exit 1
fi

exec "$PY_BIN" "$SCRIPT_DIR/install_all.py" "$@"
