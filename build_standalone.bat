@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\" (
  echo Creating .venv...
  py -3 -m venv .venv 2>nul || python -m venv .venv
)

echo Installing build dependencies...
call .venv\Scripts\pip install -q -e ".[dev]"

echo Running PyInstaller (this can take a few minutes)...
call .venv\Scripts\pyinstaller packaging\ytdlp_gui.spec --noconfirm

echo.
echo Done.
echo   Folder:  %cd%\dist\ytdlp-gui\
echo   Binary:  %cd%\dist\ytdlp-gui\ytdlp-gui.exe
echo.
echo Zip and share. Recipients do not need Python.
endlocal
