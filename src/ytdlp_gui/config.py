"""Application paths and persistent settings."""

from __future__ import annotations

import json
import os
import platform
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


def data_dir() -> Path:
    if platform.system() == "Darwin":
        base = Path.home() / "Library" / "Application Support"
    elif platform.system() == "Windows":
        base = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
    else:
        xdg = os.environ.get("XDG_DATA_HOME")
        base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / "ytdlp-gui"


@dataclass
class AppSettings:
    default_output_dir: str = ""
    ffmpeg_location: str = ""
    window_geometry: bytes | None = None

    def settings_path(self, root: Path) -> Path:
        return root / "settings.json"


def load_settings(root: Path) -> AppSettings:
    p = AppSettings().settings_path(root)
    if not p.is_file():
        return AppSettings()
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        wg = raw.get("window_geometry")
        return AppSettings(
            default_output_dir=raw.get("default_output_dir", ""),
            ffmpeg_location=raw.get("ffmpeg_location", ""),
            window_geometry=bytes.fromhex(wg) if wg else None,
        )
    except (OSError, json.JSONDecodeError, ValueError):
        return AppSettings()


def save_settings(root: Path, settings: AppSettings) -> None:
    root.mkdir(parents=True, exist_ok=True)
    d = asdict(settings)
    if settings.window_geometry is not None:
        d["window_geometry"] = settings.window_geometry.hex()
    else:
        d["window_geometry"] = None
    settings.settings_path(root).write_text(json.dumps(d, indent=2), encoding="utf-8")


def bundled_ffmpeg_dir() -> Path | None:
    if not getattr(sys, "frozen", False):
        return None
    if platform.system() == "Darwin":
        exe = Path(sys.executable).resolve()
        if exe.parent.name == "MacOS":
            res = exe.parent.parent / "Resources" / "bin"
            if res.is_dir():
                return res
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        b = Path(meipass) / "bin"
        if b.is_dir():
            return b
    return None


def resolve_ffmpeg_location(user_setting: str) -> str | None:
    import shutil

    if user_setting.strip():
        return user_setting.strip()
    bundled = bundled_ffmpeg_dir()
    if bundled:
        name = "ffmpeg.exe" if platform.system() == "Windows" else "ffmpeg"
        ff = bundled / name
        if ff.is_file():
            return str(ff)
    return shutil.which("ffmpeg")
