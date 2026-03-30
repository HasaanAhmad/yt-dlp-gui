@echo off
setlocal
cd /d "%~dp0"
if not exist .venv (
  echo Creating .venv...
  py -3 -m venv .venv 2>nul || python -m venv .venv
)
call .venv\Scripts\pip install -q -e .
.venv\Scripts\python -m ytdlp_gui %*
