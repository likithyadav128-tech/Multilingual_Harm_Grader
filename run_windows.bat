@echo off
cd /d "%~dp0"
echo Starting HarmGrader...
python -c "import sklearn,pandas,joblib,scipy,numpy; assert sklearn.__version__=='1.8.0'" 2>nul
if not errorlevel 1 (
  python app.py --open --port 8010
  pause
  exit /b
)
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
  echo Install Python 3.12, then try again.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed.
  pause
  exit /b 1
)
echo Open http://127.0.0.1:8010 in your browser after the server starts.
".venv\Scripts\python.exe" app.py --open --port 8010
pause


