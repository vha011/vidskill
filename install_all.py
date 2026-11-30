#!/usr/bin/env python3
"""Cross-platform Setup All (Windows / macOS / Linux) cho Explained Video Engine.

Tách riêng với setup_all.bat cũ. Cài đặt trọn bộ:
  1. Công cụ hệ thống: Git, Node.js, Python 3.10+, FFmpeg (winget / brew / apt / dnf / pacman)
  2. herk-edit-kit (HyperFrames + GSAP) tại <ROOT>/herk-edit-kit
  3. VieNeu-TTS + faster-whisper (venv độc lập) tại <ROOT>/VieNeu-TTS
  4. muse2api (nếu có thư mục <ROOT>/muse2api hoặc --muse-dir) + tạo vidskill/.env
  5. Nạp model giọng đọc offline (nếu có models_offline/)
  6. Đăng ký Agent Skill cho Antigravity/Gemini & Claude Code + kiểm tra nhanh

Cách chạy:
  Windows:     install_all.bat    (hoặc: python install_all.py)
  macOS/Linux: ./install_all.sh   (hoặc: python3 install_all.py)
"""
from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent
ROOT_DIR = REPO_DIR.parent
SYSTEM = platform.system()  # "Windows", "Darwin", "Linux"
IS_WIN = SYSTEM == "Windows"
IS_MAC = SYSTEM == "Darwin"
IS_LINUX = SYSTEM == "Linux"

HERK_REPO = "https://github.com/nateherkai/herk-edit-kit.git"
VIENEU_REPO = "https://github.com/pnnbao97/VieNeu-TTS.git"
MUSE2API_REPO = "https://github.com/www222fff/muse2api.git"


def banner(title: str) -> None:
    print()
    print("=" * 72)
    print(f"  {title}")
    print("=" * 72)


def run(cmd: list[str], *, cwd: Path | None = None, check: bool = True, env: dict | None = None) -> int:
    pretty = " ".join(f'"{c}"' if " " in c else c for c in cmd)
    print(f"  $ {pretty}", flush=True)
    proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=env)
    if check and proc.returncode != 0:
        raise RuntimeError(f"Lệnh thất bại (mã {proc.returncode}): {pretty}")
    return proc.returncode


def capture(cmd: list[str], *, cwd: Path | None = None) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd, cwd=str(cwd) if cwd else None,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        return proc.returncode, (proc.stdout or "").strip()
    except FileNotFoundError:
        return 127, ""


def venv_python(venv_dir: Path) -> Path:
    return venv_dir / ("Scripts/python.exe" if IS_WIN else "bin/python")


def npx_cmd() -> str:
    return "npx.cmd" if IS_WIN else "npx"


def npm_cmd() -> str:
    return "npm.cmd" if IS_WIN else "npm"


# ---------------------------------------------------------------------------
# Bước 1: Công cụ hệ thống (Windows / macOS / Linux)
# ---------------------------------------------------------------------------
def _detect_linux_pm() -> str | None:
    for pm in ("apt-get", "dnf", "pacman"):
        if shutil.which(pm):
            return pm
    return None


def _install_pkg(tool: str) -> None:
    if IS_WIN:
        if not shutil.which("winget"):
            return
        ids = {
            "git": "Git.Git",
            "node": "OpenJS.NodeJS.LTS",
            "ffmpeg": "Gyan.FFmpeg",
        }
        pkg = ids.get(tool)
        if pkg:
            print(f"  -> Tự cài {tool} bằng winget ({pkg})...")
            run(["winget", "install", "-e", "--id", pkg, "--silent",
                 "--accept-package-agreements", "--accept-source-agreements"], check=False)
    elif IS_MAC:
        if not shutil.which("brew"):
            print("  [!] Chưa có Homebrew. Cài tại https://brew.sh rồi chạy lại.")
            return
        pkgs = {"git": "git", "node": "node@22", "ffmpeg": "ffmpeg"}
        pkg = pkgs.get(tool)
        if pkg:
            print(f"  -> Tự cài {tool} bằng Homebrew ({pkg})...")
            run(["brew", "install", pkg], check=False)
    elif IS_LINUX:
        pm = _detect_linux_pm()
        if not pm:
            return
        sudo = ["sudo"] if os.geteuid() != 0 and shutil.which("sudo") else []
        mapping = {
            "apt-get": {"git": "git", "node": "nodejs", "ffmpeg": "ffmpeg"},
            "dnf": {"git": "git", "node": "nodejs", "ffmpeg": "ffmpeg"},
            "pacman": {"git": "git", "node": "nodejs", "ffmpeg": "ffmpeg"},
        }
        pkg = mapping[pm].get(tool)
        if not pkg:
            return
        print(f"  -> Tự cài {tool} bằng {pm} ({pkg})...")
        if pm == "apt-get":
            run(sudo + ["apt-get", "update", "-y"], check=False)
            run(sudo + ["apt-get", "install", "-y", pkg, "npm"] if tool == "node" else sudo + ["apt-get", "install", "-y", pkg], check=False)
        elif pm == "dnf":
            run(sudo + ["dnf", "install", "-y", pkg], check=False)
        elif pm == "pacman":
            run(sudo + ["pacman", "-Sy", "--noconfirm", pkg], check=False)


def step_system_tools() -> None:
    print(f"\n[1/6] Kiểm tra công cụ hệ thống ({SYSTEM} / {platform.machine()})...")
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    print(f"  [OK] Python {py_ver} ({sys.executable})")
    if sys.version_info < (3, 10):
        raise RuntimeError(f"Cần Python >= 3.10 (hiện tại {py_ver}).")

    for tool, hint in (
        ("git", "https://git-scm.com/"),
        ("node", "https://nodejs.org/ (LTS >= 22)"),
        ("ffmpeg", "https://ffmpeg.org/ (khuyến nghị FFmpeg 7+)"),
    ):
        if not shutil.which(tool):
            _install_pkg(tool)
        if shutil.which(tool):
            _, out = capture([tool, "-version" if tool == "ffmpeg" else "--version"])
            first = out.splitlines()[0] if out else "installed"
            print(f"  [OK] {tool}: {first}")
            if tool == "ffmpeg":
                m = re.search(r"ffmpeg version\s+(\d+)", first)
                if m and int(m.group(1)) < 7:
                    print("  [CẢNH BÁO] FFmpeg < 7: preset talking-head-edit cần FFmpeg 7+.")
        else:
            if tool == "ffmpeg":
                print(f"  [CẢNH BÁO] Chưa tìm thấy FFmpeg trong PATH (cài: {hint}). Có thể cần mở lại terminal.")
            else:
                raise RuntimeError(f"Thiếu {tool}. Hãy cài tay tại {hint} rồi chạy lại.")


# ---------------------------------------------------------------------------
# Bước 2: herk-edit-kit
# ---------------------------------------------------------------------------
def step_herk(no_pull: bool) -> None:
    print("\n[2/6] Cài đặt herk-edit-kit (HyperFrames + GSAP)...")
    (ROOT_DIR / "output").mkdir(parents=True, exist_ok=True)
    herk_dir = ROOT_DIR / "herk-edit-kit"
    if not herk_dir.exists():
        run(["git", "clone", HERK_REPO, str(herk_dir)])
    elif not no_pull:
        run(["git", "-C", str(herk_dir), "pull"], check=False)
    else:
        print(f"  -> Giữ nguyên {herk_dir} (--no-pull)")

    run([npm_cmd(), "install", "--no-audit", "--no-fund", "--onnxruntime-node-install-cuda=skip"], cwd=herk_dir)
    print("  [OK] herk-edit-kit sẵn sàng.")


# ---------------------------------------------------------------------------
# Bước 3: VieNeu-TTS
# ---------------------------------------------------------------------------
def step_vieneu(no_pull: bool) -> None:
    print("\n[3/6] Cài đặt VieNeu-TTS + faster-whisper (Offline AI Voice)...")
    tts_dir = ROOT_DIR / "VieNeu-TTS"
    if not tts_dir.exists():
        run(["git", "clone", VIENEU_REPO, str(tts_dir)])
    elif not no_pull:
        run(["git", "-C", str(tts_dir), "pull"], check=False)
    else:
        print(f"  -> Giữ nguyên {tts_dir} (--no-pull)")

    vdir = tts_dir / ".venv"
    py = venv_python(vdir)
    if not py.exists():
        run([sys.executable, "-m", "venv", str(vdir)])

    run([str(py), "-m", "pip", "install", "--upgrade", "pip"])
    req_tts = REPO_DIR / "requirements-tts.txt"
    if req_tts.exists():
        print(f"  -> Cài gói đã khóa version từ {req_tts.name}...")
        run([str(py), "-m", "pip", "install", "-r", str(req_tts)])
    else:
        deps = [
            "torch", "torchaudio", "transformers", "onnxruntime", "soundfile",
            "soxr", "kaldi-native-fbank", "tokenizers", "sea-g2p",
            "huggingface_hub", "pillow", "requests", "beautifulsoup4", "faster-whisper",
        ]
        run([str(py), "-m", "pip", "install", *deps])
    run([str(py), "-m", "pip", "install", "--no-deps", "-e", "."], cwd=tts_dir)
    print("  [OK] VieNeu-TTS sẵn sàng.")


# ---------------------------------------------------------------------------
# Bước 4: muse2api + vidskill/.env
# ---------------------------------------------------------------------------
def _ensure_vidskill_env() -> None:
    env_file = REPO_DIR / ".env"
    example = REPO_DIR / ".env.example"
    if not env_file.exists() and example.exists():
        shutil.copy2(example, env_file)
        print(f"  -> Đã tạo {env_file} từ .env.example (nhớ điền MUSE_API_KEY nếu server bật khóa).")
    elif env_file.exists():
        print(f"  [OK] Đã có {env_file}")


def step_muse2api(muse_dir: Path, clone_muse: bool, with_dev: bool) -> None:
    print("\n[4/6] Cấu hình muse2api & kết nối vidskill...")
    _ensure_vidskill_env()

    if not muse_dir.exists():
        if clone_muse:
            run(["git", "clone", MUSE2API_REPO, str(muse_dir)])
        else:
            print(f"  [INFO] Không thấy thư mục {muse_dir}. Bỏ qua cài đặt server muse2api cục bộ "
                  f"(chạy lại với --clone-muse hoặc --muse-dir <đường-dẫn> nếu muốn cài).")
            return

    vdir = muse_dir / ".venv"
    py = venv_python(vdir)
    if not py.exists():
        run([sys.executable, "-m", "venv", str(vdir)])
    run([str(py), "-m", "pip", "install", "--upgrade", "pip"])
    req_muse = REPO_DIR / "requirements-muse2api.txt"
    if req_muse.exists():
        print(f"  -> Cài gói đã khóa version từ {req_muse.name}...")
        run([str(py), "-m", "pip", "install", "-r", str(req_muse)])
        run([str(py), "-m", "pip", "install", "--no-deps", "-e", "."], cwd=muse_dir)
        if with_dev:
            run([str(py), "-m", "pip", "install", "pytest==8.3.5", "pytest-asyncio==0.25.3", "ruff==0.9.9"])
    else:
        target = ".[dev]" if with_dev else "."
        run([str(py), "-m", "pip", "install", "-e", target], cwd=muse_dir)

    muse_env = muse_dir / ".env"
    muse_example = muse_dir / ".env.example"
    if not muse_env.exists() and muse_example.exists():
        text = muse_example.read_text(encoding="utf-8")
        text = re.sub(r"^MUSE2API_DATA_DIR=.*$", "MUSE2API_DATA_DIR=data", text, flags=re.M)
        text = re.sub(r"^MUSE2API_CHROMIUM_PATH=.*$", "MUSE2API_CHROMIUM_PATH=", text, flags=re.M)
        text = re.sub(r"^MUSE2API_BROWSER_PROFILE_DIR=.*$", "MUSE2API_BROWSER_PROFILE_DIR=", text, flags=re.M)
        text = re.sub(r"^MUSE2API_DRIVER=.*$", "MUSE2API_DRIVER=browser", text, flags=re.M)
        muse_env.write_text(text, encoding="utf-8")
        print(f"  -> Đã tạo {muse_env} (driver=browser, đường dẫn tương đối & tự nhận diện Chrome/Chromium).")
    print(f"  [OK] muse2api sẵn sàng tại {muse_dir} (chạy: {py} -m muse2api)")


def setup_muse2api_autostart(muse_dir: Path) -> None:
    """Đăng ký muse2api tự chạy nền khi đăng nhập máy (Windows / macOS / Linux)
    để Chrome Extension luôn auto-sync cookie mà không cần bấm chạy tay."""
    py = venv_python(muse_dir / ".venv")
    if not py.exists():
        print("  [BỎ QUA] Chưa có .venv trong muse2api nên chưa đăng ký tự khởi động.")
        return

    log_dir = muse_dir / "data"
    log_dir.mkdir(parents=True, exist_ok=True)

    if IS_WIN:
        startup = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
        if startup.exists():
            vbs = startup / "muse2api-autostart.vbs"
            cmd = f'"{py}" -m muse2api'
            vbs.write_text(
                'Set sh = CreateObject("WScript.Shell")\n'
                f'sh.CurrentDirectory = "{muse_dir}"\n'
                f'sh.Run "{cmd.replace(chr(34), chr(34)*2)}", 0, False\n',
                encoding="utf-8",
            )
            print(f"  [OK] Đã đăng ký tự chạy nền Windows Startup: {vbs}")
    elif IS_MAC:
        agents = Path.home() / "Library" / "LaunchAgents"
        agents.mkdir(parents=True, exist_ok=True)
        plist = agents / "com.vidskill.muse2api.plist"
        plist.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            '<plist version="1.0"><dict>\n'
            '  <key>Label</key><string>com.vidskill.muse2api</string>\n'
            '  <key>WorkingDirectory</key><string>' + str(muse_dir) + '</string>\n'
            '  <key>ProgramArguments</key><array>\n'
            f'    <string>{py}</string><string>-m</string><string>muse2api</string>\n'
            '  </array>\n'
            '  <key>RunAtLoad</key><true/>\n'
            '  <key>KeepAlive</key><true/>\n'
            f'  <key>StandardOutPath</key><string>{log_dir / "muse2api.out.log"}</string>\n'
            f'  <key>StandardErrorPath</key><string>{log_dir / "muse2api.err.log"}</string>\n'
            '</dict></plist>\n',
            encoding="utf-8",
        )
        run(["launchctl", "unload", str(plist)], check=False)
        run(["launchctl", "load", str(plist)], check=False)
        print(f"  [OK] Đã đăng ký macOS LaunchAgent: {plist}")
    elif IS_LINUX:
        unit_dir = Path.home() / ".config" / "systemd" / "user"
        unit_dir.mkdir(parents=True, exist_ok=True)
        unit = unit_dir / "muse2api.service"
        unit.write_text(
            "[Unit]\nDescription=muse2api local gateway\nAfter=network.target\n\n"
            "[Service]\nType=simple\n"
            f"WorkingDirectory={muse_dir}\n"
            f"ExecStart={py} -m muse2api\n"
            "Restart=on-failure\nRestartSec=5\n\n"
            "[Install]\nWantedBy=default.target\n",
            encoding="utf-8",
        )
        if shutil.which("systemctl"):
            run(["systemctl", "--user", "daemon-reload"], check=False)
            run(["systemctl", "--user", "enable", "--now", "muse2api.service"], check=False)
        print(f"  [OK] Đã đăng ký systemd user service: {unit}")


# ---------------------------------------------------------------------------
# Bước 5: Model offline VieNeu-TTS
# ---------------------------------------------------------------------------
def step_offline_model() -> None:
    print("\n[5/6] Cấu hình model giọng đọc offline (nếu có)...")
    src = REPO_DIR / "models_offline" / "models--pnnbao-ump--VieNeu-TTS-v3-Turbo"
    dst = Path.home() / ".cache" / "huggingface" / "hub" / "models--pnnbao-ump--VieNeu-TTS-v3-Turbo"
    if src.exists():
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst)
            print(f"  [OK] Đã nạp model offline -> {dst}")
        else:
            print(f"  [OK] Model đã có sẵn trong cache: {dst}")
    else:
        print("  [INFO] Không có models_offline/. Model sẽ tự tải ở lần chạy đầu tiên.")


# ---------------------------------------------------------------------------
# Bước 6: Đăng ký Skill & kiểm tra nhanh
# ---------------------------------------------------------------------------
def step_register_skills_and_verify() -> None:
    print("\n[6/6] Đăng ký Agent Skill & kiểm tra nhanh...")
    skill_src = REPO_DIR / "SKILL.md"
    if skill_src.exists():
        targets = [
            Path.home() / ".gemini" / "config" / "skills" / "explained-video-maker" / "SKILL.md",
            Path.home() / ".claude" / "skills" / "explained-video-maker" / "SKILL.md",
        ]
        for t in targets:
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(skill_src, t)
        print("  [OK] Đã đăng ký skill cho Antigravity/Gemini và Claude Code.")

    herk_dir = ROOT_DIR / "herk-edit-kit"
    if herk_dir.exists():
        rc, _ = capture([npx_cmd(), "--no-install", "hyperframes", "--help"], cwd=herk_dir)
        if rc == 0:
            print("  [OK] HyperFrames sẵn sàng.")
        else:
            print("  [CẢNH BÁO] Chưa gọi được hyperframes. Chạy lại: cd herk-edit-kit && npm install")


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Cross-platform Setup All (Windows / macOS / Linux)")
    ap.add_argument("--skip-system", action="store_true", help="Bỏ qua bước kiểm tra/cài Git, Node, FFmpeg")
    ap.add_argument("--skip-herk", action="store_true", help="Bỏ qua cài herk-edit-kit")
    ap.add_argument("--skip-tts", action="store_true", help="Bỏ qua cài VieNeu-TTS")
    ap.add_argument("--skip-muse", action="store_true", help="Bỏ qua cài muse2api")
    ap.add_argument("--muse-dir", default=str(ROOT_DIR / "muse2api"), help="Thư mục nguồn muse2api (mặc định <ROOT>/muse2api)")
    ap.add_argument("--clone-muse", action="store_true", help="Tự git clone muse2api nếu chưa có thư mục")
    ap.add_argument("--no-dev", action="store_true", help="Không cài gói [dev] (pytest/ruff) cho muse2api")
    ap.add_argument("--no-pull", action="store_true", help="Không git pull các repo đã có")
    ap.add_argument("--autostart", action="store_true", help="Đăng ký muse2api tự chạy nền khi đăng nhập máy (Win/Mac/Linux)")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    banner(f"EXPLAINED VIDEO ENGINE — SETUP ALL ({SYSTEM})")
    print(f"  Repo (vidskill) : {REPO_DIR}")
    print(f"  Thư mục gốc     : {ROOT_DIR}")
    print(f"  Thư mục muse2api: {args.muse_dir}")

    try:
        if not args.skip_system:
            step_system_tools()
        if not args.skip_herk:
            step_herk(args.no_pull)
        if not args.skip_tts:
            step_vieneu(args.no_pull)
        if not args.skip_muse:
            step_muse2api(Path(args.muse_dir), args.clone_muse, with_dev=not args.no_dev)
            if args.autostart and Path(args.muse_dir).exists():
                setup_muse2api_autostart(Path(args.muse_dir))
        step_offline_model()
        step_register_skills_and_verify()
    except Exception as exc:
        print(f"\n[LỖI] {exc}", file=sys.stderr)
        return 1

    banner("CÀI ĐẶT HOÀN TẤT")
    print(f"  - herk-edit-kit : {ROOT_DIR / 'herk-edit-kit'}")
    print(f"  - VieNeu-TTS    : {ROOT_DIR / 'VieNeu-TTS'}")
    if Path(args.muse_dir).exists():
        print(f"  - muse2api      : {args.muse_dir}")
    print(f"  - Output        : {ROOT_DIR / 'output'}")
    print("  - Bước tiếp     : kiểm tra vidskill/.env rồi chạy `python skills-v2/_shared/scripts/muse.py check`")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
