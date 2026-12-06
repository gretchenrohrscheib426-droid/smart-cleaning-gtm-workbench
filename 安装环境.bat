@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
set "PYTHONUTF8=1"
cd /d "%~dp0"
py -3.13 -c "import sysconfig; assert not sysconfig.get_config_var('Py_GIL_DISABLED')" >nul 2>&1
if not errorlevel 1 (
  py -3.13 setup_environment.py
  goto :done
)
py -3.12 -c "import sysconfig; assert not sysconfig.get_config_var('Py_GIL_DISABLED')" >nul 2>&1
if not errorlevel 1 (
  py -3.12 setup_environment.py
  goto :done
)
py -3.11 -c "import sysconfig; assert not sysconfig.get_config_var('Py_GIL_DISABLED')" >nul 2>&1
if not errorlevel 1 (
  py -3.11 setup_environment.py
  goto :done
)
python setup_environment.py
:done
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" echo [ERROR] Installation failed. Read the message above. Existing environments are preserved.
if "%RESULT%"=="0" echo [OK] Use .venv-v2\Scripts\python.exe in PyCharm.
pause
exit /b %RESULT%
