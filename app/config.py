from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
    RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR)).resolve()
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
    RESOURCE_DIR = BASE_DIR

CONFIG_FILE = BASE_DIR / "config.json"
DEFAULT_OUTPUT_DIR = BASE_DIR / "scanned_documents"
TESSDATA_DIR = RESOURCE_DIR / "tessdata"
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
MAX_FILE_SIZE_MB = 20
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

DEFAULT_CONFIG: dict[str, Any] = {
    "output_dir": "scanned_documents",
    "tesseract_cmd": "",
    "default_ocr_lang": "vie+eng",
}


def load_config() -> dict[str, Any]:
    data = dict(DEFAULT_CONFIG)
    if CONFIG_FILE.exists():
        try:
            loaded = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data.update(loaded)
        except (OSError, json.JSONDecodeError):
            pass
    return data


def save_config(updates: dict[str, Any]) -> dict[str, Any]:
    data = load_config()
    data.update(updates)
    CONFIG_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return data


def get_output_dir(cfg: dict[str, Any] | None = None) -> Path:
    data = cfg if cfg is not None else load_config()
    raw = str(data.get("output_dir") or "").strip()
    if not raw:
        return DEFAULT_OUTPUT_DIR
    path = Path(raw)
    if not path.is_absolute():
        return (BASE_DIR / path).resolve()
    return path


def find_tesseract_cmd(cfg: dict[str, Any] | None = None) -> str | None:
    data = cfg if cfg is not None else load_config()
    configured = str(data.get("tesseract_cmd") or "").strip()
    if configured:
        return configured if Path(configured).is_file() else None

    env_cmd = os.environ.get("TESSERACT_CMD", "").strip()
    if env_cmd and Path(env_cmd).is_file():
        return env_cmd

    in_path = shutil.which("tesseract")
    if in_path:
        return in_path

    candidates = [
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Tesseract-OCR" / "tesseract.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None
