#!/bin/bash

# ============================================================================
# AIDD Platform - Complete Startup Script (Linux/Mac)
# Usage: bash start_all_services.sh
# ============================================================================

echo ""
echo "============================================================"
echo "AIDD Platform - Starting All Services"
echo "============================================================"
echo ""

# Check Python
PYTHON="${HOME}/anaconda3/envs/aidd-new/python"
if [ ! -f "$PYTHON" ]; then
    PYTHON="python"
fi

echo "[1/4] Checking Python environment..."
$PYTHON --version

# Install dependencies if needed
echo ""
echo "[2/4] Checking dependencies..."
$PYTHON -c "import fastapi" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing FastAPI and dependencies..."
    $PYTHON -m pip install fastapi uvicorn pydantic python-multipart -q
fi
echo "Dependencies OK"

# Start services
echo ""
echo "[3/4] Starting services..."
echo ""

# Service 1: Preprocess (Port 8001)
echo "Starting Preprocess Service on port 8001..."
$PYTHON services/service_preprocess.py &
sleep 2

# Service 2: Inference (Port 8002)
echo "Starting Inference Service on port 8002..."
$PYTHON services/service_inference.py &
sleep 2

# Service 3: Generation (Port 8003)
echo "Starting Generation Service on port 8003..."
$PYTHON services/service_generation.py &
sleep 2

# Service 4: Orchestration (Port 8004)
echo "Starting Orchestration Service on port 8004..."
$PYTHON services/service_orchestration.py &

echo ""
echo "============================================================"
echo "All services started successfully!"
echo "============================================================"
echo ""
echo "Service URLs:"
echo "  - Preprocess:    http://localhost:8001"
echo "  - Inference:     http://localhost:8002"
echo "  - Generation:    http://localhost:8003"
echo "  - Orchestration: http://localhost:8004"
echo ""
echo "API Documentation:"
echo "  - http://localhost:8001/docs"
echo "  - http://localhost:8002/docs"
echo "  - http://localhost:8003/docs"
echo "  - http://localhost:8004/docs"
echo ""
echo "============================================================"
echo "Press Ctrl+C to stop all services"
echo "============================================================"

# Wait for Ctrl+C
trap 'echo "Stopping all services..."; pkill -f "service_"; exit 0' INT
wait
