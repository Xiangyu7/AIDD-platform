Write-Host "==============================="
Write-Host "Setting up AIDD Platform"
Write-Host "==============================="

# Check Python version
Write-Host "Checking Python version..."
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Python is not installed or not in PATH"
    pause
    exit 1
}

# Create virtual environment if not exists
if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..."
    python -m venv venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Failed to create virtual environment"
        pause
        exit 1
    }
}

# Activate virtual environment
Write-Host "Activating virtual environment..."
& venv\Scripts\Activate.ps1
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to activate virtual environment"
    pause
    exit 1
}

# Upgrade pip
Write-Host "Upgrading pip..."
pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to upgrade pip"
    pause
    exit 1
}

# Install dependencies
Write-Host "Installing dependencies..."
pip install rdkit-pypi torch torchvision torchaudio transformers pyyaml pandas numpy matplotlib
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to install dependencies"
    pause
    exit 1
}

pip install pdbfixer openmm
if ($LASTEXITCODE -ne 0) {
    Write-Host "WARNING: Failed to install pdbfixer/openmm (optional)"
}

# Test installation
Write-Host "Testing installation..."
python -c "import rdkit; import torch; import transformers; import yaml; import pandas; import numpy; import matplotlib; print('All dependencies installed successfully!')"
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Some dependencies are missing"
    pause
    exit 1
}

Write-Host "==============================="
Write-Host "Dependencies installed successfully!"
Write-Host "==============================="

# Run AIDD Platform
Write-Host "Running AIDD Platform..."
python main_pipeline.py --num_samples 20
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to run AIDD Platform"
    pause
    exit 1
}

Write-Host "==============================="
Write-Host "AIDD Platform completed successfully!"
Write-Host "Check the output directory for results."
Write-Host "==============================="
pause
