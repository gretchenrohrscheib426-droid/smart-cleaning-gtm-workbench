@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist "app.py" goto :failed
if not exist ".venv-v2\Scripts\python.exe" goto :failed
".venv-v2\Scripts\python.exe" -c "import sysconfig,streamlit,pandas,numpy,plotly,openpyxl; assert not sysconfig.get_config_var('Py_GIL_DISABLED'); print('Python dependencies OK')"
if errorlevel 1 goto :failed
py -0p
".venv-v2\Scripts\python.exe" -m pip --version
".venv-v2\Scripts\python.exe" -m pip check
if errorlevel 1 goto :failed
echo Open http://localhost:8501 . Keep this window open. Stop with Ctrl+C.
".venv-v2\Scripts\python.exe" -m streamlit run app.py --server.address=127.0.0.1 %*
set "RESULT=%ERRORLEVEL%"
echo Server stopped. Exit code: %RESULT%
pause
exit /b %RESULT%
:failed
echo [ERROR] Missing app.py or incompatible/missing .venv-v2 dependencies.
echo Run the installation BAT in this project folder first.
pause
exit /b 1
