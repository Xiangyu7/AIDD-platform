#!/bin/bash

# AIDD Platform - Start All Services
# Usage: bash start_services.sh

echo "=========================================="
echo "AIDD Platform - Starting All Services"
echo "=========================================="

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to check if port is in use
check_port() {
    if lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null 2>&1; then
        return 0
    else
        return 1
    fi
}

# Check Python environment
echo -e "${YELLOW}Checking Python environment...${NC}"
if command -v conda &> /dev/null; then
    echo "Conda found"
    if conda env list | grep -q "aidd-new"; then
        echo "Activating conda environment: aidd-new"
        eval "$(conda shell.bash hook)"
        conda activate aidd-new
    fi
fi

# Start Preprocess Service (Port 8001)
echo -e "\n${YELLOW}Starting Preprocess Service on port 8001...${NC}"
if check_port 8001; then
    echo -e "${GREEN}Port 8001 already in use, skipping...${NC}"
else
    cd "$(dirname "$0")"
    python services/service_preprocess.py &
    echo "Preprocess service started (PID: $!)"
fi

# Wait a bit for service to start
sleep 2

# Start Inference Service (Port 8002)
echo -e "\n${YELLOW}Starting Inference Service on port 8002...${NC}"
if check_port 8002; then
    echo -e "${GREEN}Port 8002 already in use, skipping...${NC}"
else
    cd "$(dirname "$0")"
    python services/service_inference.py &
    echo "Inference service started (PID: $!)"
fi

sleep 2

# Start Generation Service (Port 8003)
echo -e "\n${YELLOW}Starting Generation Service on port 8003...${NC}"
if check_port 8003; then
    echo -e "${GREEN}Port 8003 already in use, skipping...${NC}"
else
    cd "$(dirname "$0")"
    python services/service_generation.py &
    echo "Generation service started (PID: $!)"
fi

sleep 2

# Start Orchestration Service (Port 8004)
echo -e "\n${YELLOW}Starting Orchestration Service on port 8004...${NC}"
if check_port 8004; then
    echo -e "${GREEN}Port 8004 already in use, skipping...${NC}"
else
    cd "$(dirname "$0")"
    python services/service_orchestration.py &
    echo "Orchestration service started (PID: $!)"
fi

sleep 2

echo -e "\n=========================================="
echo -e "${GREEN}All services started!${NC}"
echo "=========================================="
echo ""
echo "Service URLs:"
echo "  - Preprocess API:    http://localhost:8001"
echo "  - Inference API:     http://localhost:8002"
echo "  - Generation API:    http://localhost:8003"
echo "  - Orchestration API: http://localhost:8004"
echo ""
echo "API Documentation:"
echo "  - http://localhost:8001/docs"
echo "  - http://localhost:8002/docs"
echo "  - http://localhost:8003/docs"
echo "  - http://localhost:8004/docs"
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for Ctrl+C
trap 'echo -e "\nStopping all services..."; pkill -f "service_"; exit 0' INT
wait
