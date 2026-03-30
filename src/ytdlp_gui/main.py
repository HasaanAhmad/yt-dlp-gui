"""Application entry point."""

from __future__ import annotations

import helpers.date_helper
import helpers.file_helper
import helpers.string_helper
import helpers.validation_helper

import os
import sys

from PySide6.QtWidgets import QApplication

from ytdlp_gui.main_window import MainWindow


def main() -> None:
    os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")
    app = QApplication(sys.argv)
    app.setApplicationName("ytdlp-gui")
    app.setOrganizationName("ytdlp-gui")
    w = MainWindow()
    w.show()
    raise SystemExit(app.exec())


if __name__ == "__main__":
    main()
