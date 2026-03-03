@echo off

echo ===============================
echo Setting up AIDD Platform
echo ===============================

REM Check Python version
echo Checking Python version...
python --version
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Create virtual environment if not exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

REM Upgrade pip
echo Upgrading pip...
pip install --upgrade pip
if %errorlevel% neq 0 (
    echo ERROR: Failed to upgrade pip
    pause
    exit /b 1
)

REM Install dependencies
echo Installing dependencies...
pip install rdkit-pypi torch torchvision torchaudio transformers pyyaml pandas numpy matplotlib
if %errorlevel% neq 0 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

pip install pdbfixer openmm
if %errorlevel% neq 0 (
    echo WARNING: Failed to install pdbfixer/openmm (optional)
)

REM Test installation
echo Testing installation...
python -c "import rdkit; import torch; import transformers; import yaml; import pandas; import numpy; import matplotlib; print('All dependencies installed successfully!')"
if %errorlevel% neq 0 (
    echo ERROR: Some dependencies are missing
    pause
    exit /b 1
)

echo ===============================
echo Dependencies installed successfully!
echo ===============================

REM Run AIDD Platform
echo Running AIDD Platform...
python main_pipeline.py --num_samples 20
if %errorlevel% neq 0 (
    echo ERROR: Failed to run AIDD Platform
    pause
    exit /b 1
)

echo ===============================
echo AIDD Platform completed successfully!
echo Check the output directory for results.
echo ===============================
pause
