# ytdlp-gui

Desktop GUI for [yt-dlp](https://github.com/yt-dlp/yt-dlp): downloads, cookies, playlists, history, and live progress. Use only for content you have the right to download.

## Run the GUI (easiest)

**Option A — Terminal (macOS / Linux)**

```bash
cd /path/to/yt-downloader
chmod +x run.sh          # once
./run.sh
```

First run creates `.venv`, installs dependencies, then opens the window.

**Option B — macOS Finder**

1. In Terminal: `chmod +x "Run ytdlp-gui.command"` (once, from the project folder).
2. Double-click **`Run ytdlp-gui.command`** in Finder.

If macOS warns about an unknown developer: **Right-click → Open** (or allow under **System Settings → Privacy & Security**).

**Option C — Windows (Command Prompt)**

```bat
cd path\to\yt-downloader
run.bat
```

**Option D — manual venv**

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e "."
python -m ytdlp_gui
```

Or after install: `ytdlp-gui` (console script from `pyproject.toml`).

**ffmpeg**: Install separately (e.g. `brew install ffmpeg`) so merged video+audio works. Set a custom path under **Settings** if needed.

## Data

- Settings and SQLite history: macOS `~/Library/Application Support/ytdlp-gui/`, Linux under XDG data home, Windows under `%APPDATA%\ytdlp-gui`.

## Standalone build (share with people who have **no Python**)

You build **once** on your computer (Python + this repo). PyInstaller bundles the interpreter, yt-dlp, and Qt into a single folder or macOS `.app`. **End users do not install Python or create a venv.**

```bash
chmod +x build_standalone.sh
./build_standalone.sh
```

On Windows, run **`build_standalone.bat`** from the project folder (see [Standalone on Windows](#standalone-on-windows) below).

Or manually:

```bash
source .venv/bin/activate   # or: python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pyinstaller packaging/ytdlp_gui.spec --noconfirm
```

### Standalone on Windows

1. Install [Python 3](https://www.python.org/downloads/windows/) and enable **Add python.exe to PATH** during setup (or use the `py` launcher).
2. Open **Command Prompt** or **PowerShell** in the project folder.
3. One-shot build (creates `.venv` if needed):

   ```bat
   build_standalone.bat
   ```

   Or step by step:

   ```bat
   python -m venv .venv
   .venv\Scripts\activate
   pip install -e ".[dev]"
   pyinstaller packaging\ytdlp_gui.spec --noconfirm
   ```

4. Run the app: `dist\ytdlp-gui\ytdlp-gui.exe`

Use **forward slashes** in the spec path (`packaging/ytdlp_gui.spec`) if you prefer; both work on Windows. Build the Windows folder **on Windows** so the bundled Qt and paths match.

**What to send people**

| Your OS                     | Typical output       | What they run                                                                                       |
| --------------------------- | -------------------- | --------------------------------------------------------------------------------------------------- |
| **macOS**                   | `dist/ytdlp-gui.app` | Double-click the `.app` (zip it first). First open: **Right-click → Open** if Gatekeeper complains. |
| **macOS / Linux / Windows** | `dist/ytdlp-gui/`    | Run `ytdlp-gui` inside that folder (or `ytdlp-gui.exe` on Windows).                                 |

Build **on the same OS** you target when possible (e.g. build the Windows folder on Windows).

**ffmpeg**: Not bundled by default. For merged video+audio, recipients should install ffmpeg (e.g. `brew install ffmpeg` on Mac) or set **Settings → ffmpeg** to a downloaded binary.

## License

Unlicense / project files as you choose; yt-dlp and PySide6 have their own licenses.
