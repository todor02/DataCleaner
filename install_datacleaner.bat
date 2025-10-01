@echo off
setlocal

:: Desired minimum versions
set MIN_PYTHON=3.11
set MIN_PIP=25.2
set MIN_SETUPTOOLS=80.9.0
set MIN_WHEEL=0.45.1

:: --- 1. Check Python version ---
for /f "tokens=2 delims= " %%a in ('python --version 2^>nul') do set PY_VER=%%a


if not defined PY_VER (
    echo Python not found. Installing Python 3.11...
    curl -L -o python-installer.exe https://www.python.org/ftp/python/3.11.0/python-3.11.0-amd64.exe
    start /wait python-installer.exe /quiet InstallAllUsers=1 PrependPath=1 Include_pip=1
    del python-installer.exe
) else (
    echo Python version %PY_VER% detected.
    :: Compare version
    powershell -Command "exit ([version] '%PY_VER%' -lt [version] '%MIN_PYTHON%')"
    if %errorlevel% equ 1 (
        echo Python version is older than %MIN_PYTHON%. Updating not supported automatically.
    ) else (
        echo Python version meets requirement.
    )
)

:: --- 2. Check pip version ---
for /f "tokens=2 delims= " %%a in ('python -m pip --version 2^>nul') do set PIP_VER=%%a

powershell -Command "exit ([version] '%PIP_VER%' -lt [version] '%MIN_PIP%')"
if %errorlevel% equ 1 (
    echo Upgrading pip to %MIN_PIP% or higher...
    python -m pip install --upgrade pip --disable-pip-version-check --index-url https://pypi.org/simple --timeout 10
) else (
    echo Pip version %PIP_VER% meets requirement.
)

:: --- 3. Check setuptools version ---
for /f "tokens=2 delims= " %%a in ('python -m pip show setuptools 2^>nul ^| findstr Version') do set SETUPTOOLS_VER=%%a
powershell -Command "exit ([version] '%SETUPTOOLS_VER%' -lt [version] '%MIN_SETUPTOOLS%')"
if %errorlevel% equ 1 (
    echo Upgrading setuptools to %MIN_SETUPTOOLS% or higher...
    python -m pip install --upgrade setuptools --disable-pip-version-check --index-url https://pypi.org/simple --timeout 10
) else (
    echo Setuptools version %SETUPTOOLS_VER% meets requirement.
)

:: --- 4. Check wheel version ---
for /f "tokens=2 delims= " %%a in ('python -m pip show wheel 2^>nul ^| findstr Version') do set WHEEL_VER=%%a
powershell -Command "exit ([version] '%WHEEL_VER%' -lt [version] '%MIN_WHEEL%')"
if %errorlevel% equ 1 (
    echo Upgrading wheel to %MIN_WHEEL% or higher...
    python -m pip install --upgrade wheel --disable-pip-version-check --index-url https://pypi.org/simple --timeout 10
) else (
    echo Wheel version %WHEEL_VER% meets requirement.
)

:: --- 5. Continue with project installation ---
cd /d "%~dp0"
if not exist pyproject.toml (
    echo ERROR: pyproject.toml not found in %~dp0
    pause
    exit /b 1
)

python -m pip install -e . --disable-pip-version-check


if %ERRORLEVEL% neq 0 (
    echo [FAILED] [31mProject installation failed![0m
    pause
    exit /b 1
) else (
    echo [32mDatacleaner installed successfully![0m
)
pause