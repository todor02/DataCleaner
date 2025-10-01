#!/bin/bash
set -e

# --- Desired minimum versions ---
MIN_PYTHON="3.11"
MIN_PIP="25.2"
MIN_SETUPTOOLS="80.9.0"
MIN_WHEEL="0.45.1"

# --- 1. Check Python version ---
if ! command -v python3 &> /dev/null; then
    echo "Python not found. Installing Python $MIN_PYTHON..."
    sudo apt-get update
    sudo apt-get install -y python3 python3-pip
else
    PY_VER=$(python3 --version 2>&1 | awk '{print $2}')
    echo "Python version $PY_VER detected."

    # Compare versions
    if [ "$(printf '%s\n' "$MIN_PYTHON" "$PY_VER" | sort -V | head -n1)" != "$MIN_PYTHON" ]; then
        echo "Python version is older than $MIN_PYTHON. Please update manually."
    else
        echo "Python version meets requirement."
    fi
fi

# --- 2. Check pip version ---
if ! command -v pip3 &> /dev/null; then
    echo "pip not found, installing..."
    sudo apt-get install -y python3-pip
fi

PIP_VER=$(pip3 --version 2>&1 | awk '{print $2}')
if [ "$(printf '%s\n' "$MIN_PIP" "$PIP_VER" | sort -V | head -n1)" != "$MIN_PIP" ]; then
    echo "Upgrading pip to $MIN_PIP or higher..."
    python3 -m pip install --upgrade pip --disable-pip-version-check --index-url https://pypi.org/simple --timeout 10
else
    echo "Pip version $PIP_VER meets requirement."
fi

# --- 3. Check setuptools version ---
SETUPTOOLS_VER=$(python3 -m pip show setuptools 2>/dev/null | grep Version | awk '{print $2}')
if [ -z "$SETUPTOOLS_VER" ]; then
    echo "Setuptools not found. Installing..."
    python3 -m pip install setuptools
else
    if [ "$(printf '%s\n' "$MIN_SETUPTOOLS" "$SETUPTOOLS_VER" | sort -V | head -n1)" != "$MIN_SETUPTOOLS" ]; then
        echo "Upgrading setuptools to $MIN_SETUPTOOLS or higher..."
        python3 -m pip install --upgrade setuptools --disable-pip-version-check --index-url https://pypi.org/simple --timeout 10
    else
        echo "Setuptools version $SETUPTOOLS_VER meets requirement."
    fi
fi

# --- 4. Check wheel version ---
WHEEL_VER=$(python3 -m pip show wheel 2>/dev/null | grep Version | awk '{print $2}')
if [ -z "$WHEEL_VER" ]; then
    echo "Wheel not found. Installing..."
    python3 -m pip install wheel
else
    if [ "$(printf '%s\n' "$MIN_WHEEL" "$WHEEL_VER" | sort -V | head -n1)" != "$MIN_WHEEL" ]; then
        echo "Upgrading wheel to $MIN_WHEEL or higher..."
        python3 -m pip install --upgrade wheel --disable-pip-version-check --index-url https://pypi.org/simple --timeout 10
    else
        echo "Wheel version $WHEEL_VER meets requirement."
    fi
fi

# --- 5. Continue with project installation ---
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

if [ ! -f "pyproject.toml" ]; then
    echo "ERROR: pyproject.toml not found in $SCRIPT_DIR"
    exit 1
fi

python3 -m pip install -e . --disable-pip-version-check

if [ $? -ne 0 ]; then
    echo -e "[FAILED] \033[31mProject installation failed!\033[0m"
    exit 1
else
    echo -e "\033[32mDatacleaner installed successfully!\033[0m"
fi
