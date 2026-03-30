"""Background workers: metadata extraction and download process."""

from __future__ import annotations

import re
import sys
from typing import Any

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, QThread, Signal

from ytdlp_gui.ytdlp_options import DownloadOptions, build_argv, ydl_opts_for_extract


class ExtractThread(QThread):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, url: str, ffmpeg: str | None) -> None:
        super().__init__()
        self._url = url
        self._ffmpeg = ffmpeg

    def run(self) -> None:
        try:
            import yt_dlp

            opts = ydl_opts_for_extract(self._ffmpeg)
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self._url, download=False)
            if info is None:
                self.finished.emit(None)
                return
            if "entries" in info:
                info = info["entries"][0] if info["entries"] else None
            safe: dict[str, Any] = {}
            if isinstance(info, dict):
                for k in ("id", "title", "duration", "webpage_url", "uploader"):
                    if k in info:
                        safe[k] = info[k]
            self.finished.emit(safe)
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


class FullInfoFetchThread(QThread):
    """Fetch full extract_info including formats for quality picker."""

    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, url: str, ffmpeg: str | None) -> None:
        super().__init__()
        self._url = url
        self._ffmpeg = ffmpeg

    def run(self) -> None:
        try:
            import yt_dlp

            opts = ydl_opts_for_extract(self._ffmpeg)
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self._url, download=False)
            if info is None:
                self.finished.emit(None)
                return
            if "entries" in info:
                info = info["entries"][0] if info["entries"] else None
            self.finished.emit(info)
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


class DownloadProcess(QObject):
    """Runs yt-dlp as subprocess for cancellable downloads."""

    line_out = Signal(str)
    line_err = Signal(str)
    finished = Signal(int, str)  # exit_code, combined_tail
    started = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._proc = QProcess(self)
        self._buf: list[str] = []
        self._proc.readyReadStandardOutput.connect(self._on_out)
        self._proc.readyReadStandardError.connect(self._on_err)
        self._proc.finished.connect(self._on_finished)

    def _on_out(self) -> None:
        data = bytes(self._proc.readAllStandardOutput()).decode("utf-8", errors="replace")
        for line in data.splitlines():
            line = line.rstrip("\r\n")
            if line:
                self._buf.append(line)
                if len(self._buf) > 400:
                    self._buf = self._buf[-200:]
                self.line_out.emit(line)

    def _on_err(self) -> None:
        data = bytes(self._proc.readAllStandardError()).decode("utf-8", errors="replace")
        for line in data.splitlines():
            line = line.rstrip("\r\n")
            if line:
                self._buf.append(line)
                if len(self._buf) > 400:
                    self._buf = self._buf[-200:]
                self.line_err.emit(line)

    def _on_finished(self, code: int, status: QProcess.ExitStatus) -> None:  # noqa: ARG002
        tail = "\n".join(self._buf[-80:])
        self.finished.emit(int(code), tail)
        self._buf.clear()

    def start(self, opts: DownloadOptions) -> None:
        argv = build_argv(opts)
        prog = sys.executable
        args = ["-m", "yt_dlp", *argv]
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONUTF8", "1")
        self._proc.setProcessEnvironment(env)
        self._proc.setProgram(prog)
        self._proc.setArguments(args)
        if opts.output_dir:
            self._proc.setWorkingDirectory(opts.output_dir)
        self._proc.start()
        self.started.emit()

    def cancel(self) -> None:
        if self._proc.state() != QProcess.NotRunning:
            self._proc.kill()
            self._proc.waitForFinished(5000)

    def is_running(self) -> bool:
        return self._proc.state() != QProcess.NotRunning


_RE_TITLE = re.compile(r"\[download\] Destination:\s*(.+)$")
_RE_MERGE = re.compile(r'Merging formats into "(.+)"')
_RE_DEST = re.compile(r"\[download\] (.+) has already been downloaded")


def guess_filepath_from_log(lines: list[str]) -> str | None:
    """Best-effort path from yt-dlp log lines."""
    for line in reversed(lines):
        m = _RE_MERGE.search(line)
        if m:
            return m.group(1).strip()
        m = _RE_TITLE.search(line)
        if m:
            return m.group(1).strip()
        m = _RE_DEST.search(line)
        if m:
            return m.group(1).strip()
    return None
