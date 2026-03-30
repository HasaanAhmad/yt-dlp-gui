"""Main window: step-by-step wizard, queue, responsive splitter layout."""

from __future__ import annotations

import re
import uuid
import webbrowser
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QCloseEvent, QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ytdlp_gui import __version__
from ytdlp_gui.config import data_dir, load_settings, resolve_ffmpeg_location, save_settings
from ytdlp_gui.format_utils import build_video_format_rows
from ytdlp_gui.history_db import Status, add_download, connect, delete_all, list_recent, update
from ytdlp_gui.presets import SORT_PRESETS
from ytdlp_gui.workers import DownloadProcess, FullInfoFetchThread, guess_filepath_from_log
from ytdlp_gui.ytdlp_options import DownloadOptions, build_argv


@dataclass
class QueueItem:
    qid: str
    url: str
    title: str
    options: DownloadOptions
    status: str = "pending"
    history_id: int | None = None


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"ytdlp-gui {__version__}")
        self.setMinimumSize(720, 520)
        self.resize(1100, 720)

        self._root = data_dir()
        self._settings = load_settings(self._root)
        self._conn = connect(self._root / "history.db")

        self._download_proc = DownloadProcess(self)
        self._download_proc.line_err.connect(self._on_proc_line)
        self._download_proc.line_out.connect(self._on_proc_line)
        self._download_proc.finished.connect(self._on_proc_finished)

        self._log_lines: list[str] = []
        self._current_history_id: int | None = None
        self._current_queue_item: QueueItem | None = None
        self._fetch_thread: FullInfoFetchThread | None = None

        self._queue: list[QueueItem] = []
        self._video_rows: list[dict] = []
        self._last_info: dict | None = None

        central = QWidget(self)
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(8, 8, 8, 8)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(6)
        root_layout.addWidget(splitter, 1)

        left_wrap = QWidget()
        left_wrap.setMinimumWidth(380)
        left_wrap.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        left_l = QVBoxLayout(left_wrap)
        left_l.setContentsMargins(0, 0, 0, 0)

        left_l.addWidget(QLabel("<b>1. Link</b> → <b>2. Video / Audio</b> → queue"))
        self._stack = QStackedWidget()
        self._stack.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        left_l.addWidget(self._stack, 1)

        self._build_page_link()
        self._build_page_format()

        right = QWidget()
        right.setMinimumWidth(300)
        right_l = QVBoxLayout(right)
        right_l.setContentsMargins(0, 0, 0, 0)

        right_l.addWidget(QLabel("<b>Download queue</b>"))
        self._queue_table = QTableWidget(0, 4)
        self._queue_table.setHorizontalHeaderLabels(["#", "URL", "Status", "Title"])
        self._queue_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._queue_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self._queue_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._queue_table.setAlternatingRowColors(True)
        right_l.addWidget(self._queue_table, 1)

        right_l.addWidget(QLabel("Progress"))
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)
        self._progress.setFormat("Idle")
        right_l.addWidget(self._progress)

        right_l.addWidget(QLabel("Log"))
        self._log = QPlainTextEdit()
        self._log.setReadOnly(True)
        self._log.setMinimumHeight(100)
        self._log.setMaximumHeight(200)
        right_l.addWidget(self._log, 1)

        qbtn = QHBoxLayout()
        self._btn_cancel = QPushButton("Cancel current")
        self._btn_cancel.setEnabled(False)
        self._btn_cancel.clicked.connect(self._cancel_download)
        self._btn_remove = QPushButton("Remove pending")
        self._btn_remove.clicked.connect(self._remove_selected_queue)
        self._btn_new = QPushButton("New download")
        self._btn_new.clicked.connect(self._goto_step1)
        doc = QPushButton("yt-dlp docs")
        doc.clicked.connect(lambda: webbrowser.open("https://github.com/yt-dlp/yt-dlp#readme"))
        qbtn.addWidget(self._btn_cancel)
        qbtn.addWidget(self._btn_remove)
        qbtn.addWidget(self._btn_new)
        qbtn.addStretch(1)
        qbtn.addWidget(doc)
        right_l.addLayout(qbtn)

        splitter.addWidget(left_wrap)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        bottom_tabs = QTabWidget()
        bottom_tabs.setMaximumHeight(260)
        self._build_history_tab(bottom_tabs)
        self._build_settings_tab(bottom_tabs)
        root_layout.addWidget(bottom_tabs)

        g = self._settings.window_geometry
        if g:
            self.restoreGeometry(g)

    def _scroll_wrap(self, inner: QWidget) -> QScrollArea:
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        sc.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        sc.setWidget(inner)
        return sc

    def _build_page_link(self) -> None:
        page = QWidget()
        v = QVBoxLayout(page)
        v.addWidget(QLabel("<h3>Paste a link</h3>"))
        v.addWidget(QLabel("Supports playlists and many sites via yt-dlp."))
        self._url_edit = QLineEdit()
        self._url_edit.setPlaceholderText("https://…")
        self._url_edit.setMinimumHeight(36)
        v.addWidget(self._url_edit)
        row = QHBoxLayout()
        self._btn_continue = QPushButton("Continue →")
        self._btn_continue.setDefault(True)
        self._btn_continue.clicked.connect(self._on_step1_continue)
        row.addStretch(1)
        row.addWidget(self._btn_continue)
        v.addLayout(row)
        v.addStretch(1)
        self._stack.addWidget(self._scroll_wrap(page))

    def _build_page_format(self) -> None:
        page = QWidget()
        v = QVBoxLayout(page)
        v.addWidget(QLabel("<h3>Choose format</h3>"))
        self._media_tabs = QTabWidget()
        self._media_tabs.addTab(self._build_video_tab(), "Video")
        self._media_tabs.addTab(self._build_audio_tab(), "Audio")
        v.addWidget(self._media_tabs, 1)
        out_row = QHBoxLayout()
        self._out_dir = QLineEdit()
        if self._settings.default_output_dir:
            self._out_dir.setText(self._settings.default_output_dir)
        br = QPushButton("Output folder…")
        br.clicked.connect(self._browse_out_dir)
        out_row.addWidget(QLabel("Save to:"))
        out_row.addWidget(self._out_dir, 1)
        out_row.addWidget(br)
        v.addLayout(out_row)
        nav = QHBoxLayout()
        self._btn_back = QPushButton("← Back")
        self._btn_back.clicked.connect(lambda: self._stack.setCurrentIndex(0))
        self._btn_add_q = QPushButton("Add to queue")
        self._btn_add_q.clicked.connect(self._add_to_queue)
        nav.addWidget(self._btn_back)
        nav.addStretch(1)
        nav.addWidget(self._btn_add_q)
        v.addLayout(nav)
        self._stack.addWidget(self._scroll_wrap(page))

    def _build_video_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        self._video_table = QTableWidget(0, 6)
        self._video_table.setHorizontalHeaderLabels(["ID / mode", "Resolution", "Ext", "FPS", "Size", "Video codec"])
        self._video_table.horizontalHeader().setStretchLastSection(True)
        self._video_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._video_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._video_table.setAlternatingRowColors(True)
        v.addWidget(self._video_table, 1)
        merge_row = QHBoxLayout()
        merge_row.addWidget(QLabel("Container (merge):"))
        self._merge_fmt = QComboBox()
        for x in ("mp4", "mkv", "webm"):
            self._merge_fmt.addItem(x)
        merge_row.addWidget(self._merge_fmt)
        merge_row.addStretch(1)
        v.addLayout(merge_row)
        return w

    def _build_audio_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.addWidget(QLabel("Audio only — smaller file, no video track."))
        self._audio_fmt = QComboBox()
        for x in ("best", "mp3", "m4a", "opus", "wav"):
            self._audio_fmt.addItem(x)
        v.addWidget(self._audio_fmt)
        v.addStretch(1)
        return w

    def _build_history_tab(self, tabs: QTabWidget) -> None:
        w = QWidget()
        tabs.addTab(w, "History")
        lay = QVBoxLayout(w)
        self._hist_table = QTableWidget(0, 6)
        self._hist_table.setHorizontalHeaderLabels(["ID", "URL", "Title", "Status", "Path", "Error"])
        self._hist_table.horizontalHeader().setStretchLastSection(True)
        lay.addWidget(self._hist_table)
        h = QHBoxLayout()
        ref = QPushButton("Refresh")
        ref.clicked.connect(self._refresh_history)
        openf = QPushButton("Open folder")
        openf.clicked.connect(self._hist_open_folder)
        clr = QPushButton("Clear")
        clr.clicked.connect(self._hist_clear)
        h.addWidget(ref)
        h.addWidget(openf)
        h.addWidget(clr)
        h.addStretch(1)
        lay.addLayout(h)
        self._refresh_history()

    def _build_settings_tab(self, tabs: QTabWidget) -> None:
        w = QWidget()
        tabs.addTab(w, "Settings")
        outer = QVBoxLayout(w)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        fl = QFormLayout(inner)
        self._set_default_dir = QLineEdit(self._settings.default_output_dir)
        b = QPushButton("Browse…")
        b.clicked.connect(self._browse_default_dir)
        row = QHBoxLayout()
        row.addWidget(self._set_default_dir, 1)
        row.addWidget(b)
        rw = QWidget()
        rw.setLayout(row)
        fl.addRow("Default folder:", rw)
        self._set_ffmpeg = QLineEdit(self._settings.ffmpeg_location)
        fb = QPushButton("Browse…")
        fb.clicked.connect(self._browse_ffmpeg)
        row2 = QHBoxLayout()
        row2.addWidget(self._set_ffmpeg, 1)
        row2.addWidget(fb)
        rw2 = QWidget()
        rw2.setLayout(row2)
        fl.addRow("ffmpeg:", rw2)
        self._cookies_file = QLineEdit()
        cb = QPushButton("…")
        cb.clicked.connect(self._browse_cookies)
        cr = QHBoxLayout()
        cr.addWidget(self._cookies_file, 1)
        cr.addWidget(cb)
        cw = QWidget()
        cw.setLayout(cr)
        fl.addRow("Cookies file:", cw)
        self._cookies_browser = QLineEdit()
        self._cookies_browser.setPlaceholderText("e.g. chrome — optional")
        fl.addRow("Cookies from browser:", self._cookies_browser)
        self._proxy = QLineEdit()
        fl.addRow("Proxy:", self._proxy)
        self._custom_args = QPlainTextEdit()
        self._custom_args.setPlaceholderText("Extra yt-dlp arguments")
        self._custom_args.setMaximumHeight(72)
        fl.addRow("Extra args:", self._custom_args)
        scroll.setWidget(inner)
        outer.addWidget(scroll)
        save = QPushButton("Save settings")
        save.clicked.connect(self._save_settings_clicked)
        outer.addWidget(save)

    def closeEvent(self, event: QCloseEvent) -> None:
        self._settings.window_geometry = self.saveGeometry().data()
        save_settings(self._root, self._settings)
        self._conn.close()
        event.accept()

    def _browse_out_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Output", self._out_dir.text() or str(Path.home()))
        if d:
            self._out_dir.setText(d)

    def _browse_cookies(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "Cookies", str(Path.home()))
        if f:
            self._cookies_file.setText(f)

    def _browse_default_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Default", self._set_default_dir.text() or str(Path.home()))
        if d:
            self._set_default_dir.setText(d)

    def _browse_ffmpeg(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "ffmpeg", "/usr/local/bin")
        if f:
            self._set_ffmpeg.setText(f)

    def _save_settings_clicked(self) -> None:
        self._settings.default_output_dir = self._set_default_dir.text().strip()
        self._settings.ffmpeg_location = self._set_ffmpeg.text().strip()
        save_settings(self._root, self._settings)
        QMessageBox.information(self, "Settings", "Saved.")

    def _ffmpeg_resolved(self) -> str | None:
        return resolve_ffmpeg_location(self._settings.ffmpeg_location)

    def _common_opts(self, output_dir: str) -> dict:
        ff = self._ffmpeg_resolved() or ""
        return {
            "output_template": "%(title)s [%(id)s].%(ext)s",
            "output_dir": output_dir,
            "paths_temp": "",
            "remux_video": "",
            "subtitles": False,
            "sub_langs": "en.*",
            "write_auto_subs": False,
            "embed_subs": False,
            "write_thumbnail": False,
            "embed_thumbnail": False,
            "embed_metadata": False,
            "cookies_file": self._cookies_file.text().strip(),
            "cookies_from_browser": self._cookies_browser.text().strip(),
            "proxy": self._proxy.text().strip(),
            "socket_timeout": "",
            "limit_rate": "",
            "retries": "10",
            "concurrent_fragments": "4",
            "playlist_items": "",
            "download_archive": "",
            "simulate": False,
            "verbose": False,
            "no_mtime": True,
            "ffmpeg_location": ff,
            "custom_args": self._custom_args.toPlainText(),
            "ignore_errors": False,
            "abort_on_error": False,
            "write_info_json": False,
            "flat_playlist": False,
            "no_playlist": False,
            "yes_playlist": False,
        }

    def _on_step1_continue(self) -> None:
        url = self._url_edit.text().strip()
        if not url:
            QMessageBox.warning(self, "Link", "Paste a URL first.")
            return
        if self._fetch_thread and self._fetch_thread.isRunning():
            return
        self._btn_continue.setEnabled(False)
        self._btn_continue.setText("Loading…")
        self._fetch_thread = FullInfoFetchThread(url, self._ffmpeg_resolved())
        self._fetch_thread.finished.connect(self._on_formats_loaded)
        self._fetch_thread.failed.connect(self._on_formats_failed)
        self._fetch_thread.finished.connect(self._fetch_thread.deleteLater)
        self._fetch_thread.failed.connect(self._fetch_thread.deleteLater)
        self._fetch_thread.start()

    def _on_formats_failed(self, err: str) -> None:
        self._btn_continue.setEnabled(True)
        self._btn_continue.setText("Continue →")
        QMessageBox.critical(self, "Could not load", err)

    def _on_formats_loaded(self, info: object) -> None:
        self._btn_continue.setEnabled(True)
        self._btn_continue.setText("Continue →")
        if not isinstance(info, dict):
            QMessageBox.warning(self, "Error", "No information returned.")
            return
        self._last_info = info
        title = info.get("title") or info.get("id") or "Video"
        formats = info.get("formats") or []
        self._video_rows = build_video_format_rows(formats)

        self._video_table.setRowCount(0)
        self._video_table.insertRow(0)
        self._video_table.setItem(0, 0, QTableWidgetItem("auto"))
        self._video_table.setItem(0, 1, QTableWidgetItem("Best quality"))
        self._video_table.setItem(0, 2, QTableWidgetItem("—"))
        self._video_table.setItem(0, 3, QTableWidgetItem("—"))
        self._video_table.setItem(0, 4, QTableWidgetItem("—"))
        self._video_table.setItem(0, 5, QTableWidgetItem("bv*+ba/b"))
        for i, r in enumerate(self._video_rows):
            row = i + 1
            self._video_table.insertRow(row)
            self._video_table.setItem(row, 0, QTableWidgetItem(r["format_id"]))
            self._video_table.setItem(row, 1, QTableWidgetItem(r["resolution"]))
            self._video_table.setItem(row, 2, QTableWidgetItem(r["ext"]))
            self._video_table.setItem(row, 3, QTableWidgetItem(r["fps_s"]))
            self._video_table.setItem(row, 4, QTableWidgetItem(r["size"]))
            self._video_table.setItem(row, 5, QTableWidgetItem(r["vcodec"][:20]))
        self._video_table.selectRow(0)
        self._stack.setCurrentIndex(1)
        self.setWindowTitle(f"ytdlp-gui {__version__} — {str(title)[:50]}")

    def _options_from_wizard(self) -> DownloadOptions | None:
        url = self._url_edit.text().strip()
        if not url:
            QMessageBox.warning(self, "URL", "Missing URL.")
            return None
        out = self._out_dir.text().strip()
        if not out:
            QMessageBox.warning(self, "Folder", "Choose an output folder.")
            return None
        Path(out).mkdir(parents=True, exist_ok=True)
        c = self._common_opts(out)

        if self._media_tabs.currentIndex() == 1:
            af = self._audio_fmt.currentText()
            return DownloadOptions(
                urls=[url],
                format_selector="ba/b",
                format_sort="",
                merge_output_format="",
                extract_audio=True,
                audio_format=af,
                audio_quality="5",
                **c,
            )

        row = self._video_table.currentRow()
        if row < 0:
            row = 0
        if row == 0:
            fmt = "bv*+ba/b"
            sort = SORT_PRESETS["Max quality (res, fps, codec)"]
        else:
            vr = self._video_rows[row - 1]
            fmt = vr["selector"]
            sort = ""
        return DownloadOptions(
            urls=[url],
            format_selector=fmt,
            format_sort=sort,
            merge_output_format=self._merge_fmt.currentText(),
            extract_audio=False,
            audio_format="best",
            audio_quality="5",
            **c,
        )

    def _add_to_queue(self) -> None:
        opts = self._options_from_wizard()
        if opts is None:
            return
        title = ""
        if self._last_info:
            title = str(self._last_info.get("title") or "")
        item = QueueItem(
            qid=str(uuid.uuid4())[:8],
            url=opts.urls[0],
            title=title[:100],
            options=opts,
        )
        self._queue.append(item)
        self._refresh_queue_table()
        self._try_start_next()

    def _refresh_queue_table(self) -> None:
        self._queue_table.setRowCount(len(self._queue))
        for i, it in enumerate(self._queue):
            self._queue_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self._queue_table.setItem(i, 1, QTableWidgetItem(it.url[:55]))
            self._queue_table.setItem(i, 2, QTableWidgetItem(it.status))
            self._queue_table.setItem(i, 3, QTableWidgetItem(it.title))

    def _try_start_next(self) -> None:
        if self._download_proc.is_running():
            return
        pending = next((x for x in self._queue if x.status == "pending"), None)
        if not pending:
            self._progress.setFormat("Idle")
            self._btn_cancel.setEnabled(False)
            return

        pending.status = "running"
        self._current_queue_item = pending
        self._refresh_queue_table()

        hid = add_download(self._conn, pending.url, pending.options.output_dir)
        self._current_history_id = hid
        pending.history_id = hid
        update(self._conn, hid, status=Status.running, title=pending.title or None)

        self._log_lines.clear()
        self._log.clear()
        self._append_log(" ".join(["python", "-m", "yt_dlp", *build_argv(pending.options)[:36]]) + " …")
        self._progress.setRange(0, 0)
        self._progress.setFormat("Starting…")
        self._btn_cancel.setEnabled(True)
        self._download_proc.start(pending.options)

    def _append_log(self, text: str) -> None:
        self._log.appendPlainText(text)
        self._log_lines.append(text)
        if len(self._log_lines) > 5000:
            self._log_lines = self._log_lines[-2500:]

    def _on_proc_line(self, line: str) -> None:
        self._append_log(line)
        if "download:" in line or "[download]" in line:
            self._progress.setFormat(line[:100])
            m = re.search(r"(\d+\.?\d*)%", line)
            if m:
                try:
                    pct = float(m.group(1))
                    self._progress.setRange(0, 100)
                    self._progress.setValue(int(pct))
                except (ValueError, TypeError):
                    pass

    def _cancel_download(self) -> None:
        self._download_proc.cancel()
        if self._current_queue_item:
            self._current_queue_item.status = "cancelled"
            if self._current_history_id:
                update(self._conn, self._current_history_id, status=Status.cancelled, error="Cancelled")
        self._current_queue_item = None
        self._current_history_id = None
        self._append_log("Cancelled.")
        self._btn_cancel.setEnabled(False)
        self._refresh_queue_table()
        self._try_start_next()

    def _remove_selected_queue(self) -> None:
        r = self._queue_table.currentRow()
        if r < 0 or r >= len(self._queue):
            return
        it = self._queue[r]
        if it.status != "pending":
            QMessageBox.information(self, "Queue", "Only pending items can be removed.")
            return
        self._queue.pop(r)
        self._refresh_queue_table()

    def _on_proc_finished(self, code: int, tail: str) -> None:
        path = guess_filepath_from_log(self._log_lines)
        item = self._current_queue_item
        self._current_queue_item = None
        hid = self._current_history_id
        self._current_history_id = None

        if item:
            item.status = "done" if code == 0 else "failed"
            if hid:
                if code == 0:
                    update(self._conn, hid, filepath=path, status=Status.completed, error=None)
                else:
                    err = tail[-2000:] if tail else f"exit {code}"
                    update(self._conn, hid, filepath=path, status=Status.failed, error=err)

        self._refresh_queue_table()
        self._refresh_history()
        self._progress.setRange(0, 100)
        self._progress.setValue(100 if code == 0 else 0)
        self._progress.setFormat("Done" if code == 0 else f"Failed ({code})")
        self._btn_cancel.setEnabled(False)
        self._try_start_next()

    def _goto_step1(self) -> None:
        self._stack.setCurrentIndex(0)
        self._url_edit.clear()
        self._url_edit.setFocus()
        self.setWindowTitle(f"ytdlp-gui {__version__}")

    def _hist_open_folder(self) -> None:
        r = self._hist_table.currentRow()
        if r < 0:
            return
        p_item = self._hist_table.item(r, 4)
        p = p_item.text() if p_item else ""
        if p and Path(p).is_file():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(p).parent)))
            return
        od = list_recent(self._conn)
        if r < len(od) and od[r].output_dir:
            QDesktopServices.openUrl(QUrl.fromLocalFile(od[r].output_dir))

    def _hist_clear(self) -> None:
        if QMessageBox.question(self, "Clear", "Delete all history?") != QMessageBox.StandardButton.Yes:
            return
        delete_all(self._conn)
        self._refresh_history()

    def _refresh_history(self) -> None:
        rows = list_recent(self._conn)
        self._hist_table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            self._hist_table.setItem(i, 0, QTableWidgetItem(str(r.id)))
            self._hist_table.setItem(i, 1, QTableWidgetItem(r.url[:120]))
            self._hist_table.setItem(i, 2, QTableWidgetItem((r.title or "")[:80]))
            self._hist_table.setItem(i, 3, QTableWidgetItem(r.status))
            self._hist_table.setItem(i, 4, QTableWidgetItem(r.filepath or ""))
            self._hist_table.setItem(i, 5, QTableWidgetItem((r.error or "")[:200]))
