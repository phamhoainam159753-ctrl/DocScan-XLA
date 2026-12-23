from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

from app import create_app
from app.config import BASE_DIR, TESSDATA_DIR, find_tesseract_cmd

TESSERACT_INSTALLER_URL = (
    "https://github.com/UB-Mannheim/tesseract/releases/download/"
    "v5.4.0.20240606/tesseract-ocr-w64-setup-5.4.0.20240606.exe"
)


def _configure_console() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if hasattr(sys.stderr, "reconfigure"):
        try:
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _copy_bundled_tessdata(tesseract_exe: str) -> None:
    tess_dir = Path(tesseract_exe).resolve().parent / "tessdata"
    try:
        tess_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return
    if not TESSDATA_DIR.is_dir():
        return
    for lang in ("eng", "vie"):
        src = TESSDATA_DIR / f"{lang}.traineddata"
        dst = tess_dir / f"{lang}.traineddata"
        if src.is_file() and not dst.is_file():
            try:
                shutil.copy2(src, dst)
                print(f"  -> Da chep goi ngon ngu OCR: {lang}.traineddata")
            except OSError:
                pass


def _ensure_tesseract_ocr() -> None:
    cmd = find_tesseract_cmd()
    if not cmd and getattr(sys, "frozen", False):
        print("[OCR] Chua tim thay Tesseract OCR. Dang tu dong tai va cai dat (khong can Admin)...")
        install_dir = Path(os.environ.get("LOCALAPPDATA", str(BASE_DIR))) / "Programs" / "Tesseract-OCR"
        installer_path = Path(tempfile.gettempdir()) / "tesseract-ocr-setup-5.4.0.exe"
        try:
            if not installer_path.is_file() or installer_path.stat().st_size < 1_000_000:
                print("  -> Dang tai bo cai Tesseract 5.4.0...")
                urllib.request.urlretrieve(TESSERACT_INSTALLER_URL, installer_path)
            print("  -> Dang cai dat ngam Tesseract OCR...")
            proc = subprocess.run(
                [str(installer_path), "/S", "/CURRENTUSER", f"/D={install_dir}"],
                check=False,
            )
            if proc.returncode != 0:
                print(f"[CANH BAO] Bo cai Tesseract tra ve ma loi {proc.returncode}.")
            cmd = find_tesseract_cmd()
        except Exception as exc:
            print(f"[CANH BAO] Khong the tu dong cai Tesseract OCR: {exc}")
            print("           Ung dung van dung binh thuong cho quet & xuat PDF.")
            return

    if cmd:
        _copy_bundled_tessdata(cmd)
        print(f"[OCR] Tesseract san sang: {cmd}")
    else:
        print("[OCR] Chua co Tesseract OCR (chuc nang quet & xuat PDF van hoat dong binh thuong).")


def _server_ready(health_url: str) -> bool:
    try:
        with urllib.request.urlopen(health_url, timeout=1.5) as resp:
            return resp.status == 200
    except Exception:
        return False


def _open_browser_when_ready(target_url: str, health_url: str) -> None:
    for _ in range(40):
        time.sleep(0.4)
        if _server_ready(health_url):
            webbrowser.open(target_url)
            return


app = create_app()


def main() -> None:
    _configure_console()
    port = int(os.environ.get("PORT", "5000"))
    host = os.environ.get("HOST", "127.0.0.1")
    url = f"http://{host}:{port}"
    health_url = f"{url}/api/settings"
    no_browser = os.environ.get("DOCSCAN_NO_BROWSER", "") == "1"

    print("=====================================================")
    print("   DocScan XLA - Ung dung Quet Tai Lieu Tu Dong")
    print("=====================================================")

    if _server_ready(health_url):
        print(f"Ung dung da dang chay tai {url}")
        if not no_browser:
            webbrowser.open(url)
        return

    _ensure_tesseract_ocr()
    print(f"Dang mo giao dien tai {url}")
    print("Giu cua so nay mo khi su dung. Dong cua so hoac nhan Ctrl+C de tat.")
    print()

    if not no_browser:
        threading.Thread(
            target=_open_browser_when_ready,
            args=(url, health_url),
            daemon=True,
        ).start()

    app.run(host=host, port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\n[LOI] Khong the khoi chay DocScan XLA: {exc}")
        if getattr(sys, "frozen", False):
            input("Nhan Enter de dong cua so...")
        raise
