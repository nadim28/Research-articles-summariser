@echo off
REM Start the research summariser using the repository virtual environment.
setlocal enabledelayedexpansion
set "SCRIPT_DIR=%~dp0"
set "ROOT_DIR=%SCRIPT_DIR%..\.."
set "PYTHON_PATH=%ROOT_DIR%\.venv\Scripts\python.exe"
if not exist "%PYTHON_PATH%" (
    echo Virtual environment not found at "%PYTHON_PATH%"
    echo Please activate the repository virtual environment or run this from the repository root.
    pause
    exit /b 1
)
"%PYTHON_PATH%" "%SCRIPT_DIR%app.py"
