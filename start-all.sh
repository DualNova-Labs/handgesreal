#!/bin/bash

# Gesture Talk - Start All Services
# This script starts both the backend and frontend servers

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Print banner
echo ""
echo -e "${CYAN}╔═══════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║           🤟 Gesture Talk - Full Stack 🤟             ║${NC}"
echo -e "${CYAN}║    Starting Backend API and Frontend Dev Server       ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════╝${NC}"
echo ""

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check if we're in the right directory
if [ ! -d "backend" ]; then
    echo -e "${RED}[ERROR] Backend directory not found!${NC}"
    echo "Please run this script from the frontend directory."
    exit 1
fi

if [ ! -f "package.json" ]; then
    echo -e "${RED}[ERROR] package.json not found!${NC}"
    echo "Please run this script from the frontend directory."
    exit 1
fi

# Check if backend virtual environment exists
if [ ! -f "backend/venv/bin/python" ] && [ ! -f "backend/.venv/bin/python" ]; then
    echo -e "${YELLOW}[WARNING] Backend virtual environment not found.${NC}"
    echo "Creating virtual environment and installing dependencies..."
    cd backend
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    cd ..
    echo -e "${GREEN}[OK] Backend dependencies installed.${NC}"
fi

# Determine venv path
if [ -f "backend/venv/bin/python" ]; then
    VENV_PATH="backend/venv"
elif [ -f "backend/.venv/bin/python" ]; then
    VENV_PATH="backend/.venv"
else
    VENV_PATH="backend/venv"
fi

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo -e "${YELLOW}[WARNING] Node modules not found.${NC}"
    echo "Installing frontend dependencies..."
    npm install
    echo -e "${GREEN}[OK] Frontend dependencies installed.${NC}"
fi

# Initialize database if needed
if [ ! -f "backend/gesture_talk.db" ]; then
    echo -e "${YELLOW}[INFO] Initializing database...${NC}"
    cd backend
    source $VENV_PATH/bin/activate 2>/dev/null || source venv/bin/activate
    python -c "
import asyncio
from app.models import User, Gesture, GestureCategory, Translation, TranslationSession, MLModel, TrainingJob, TrainingMetrics, Dataset, DatasetSample
from app.core.database import create_tables, init_db

async def setup():
    await create_tables()
    await init_db()

asyncio.run(setup())
"
    cd ..
    echo -e "${GREEN}[OK] Database initialized.${NC}"
fi

echo ""
echo -e "${BLUE}[INFO] Starting Backend Server on http://localhost:8000${NC}"
echo -e "${BLUE}[INFO] Starting Frontend Server on http://localhost:5173${NC}"
echo ""
echo -e "${YELLOW}[TIP] Press Ctrl+C to stop the servers${NC}"
echo ""

# Function to cleanup background processes on exit
cleanup() {
    echo ""
    echo -e "${YELLOW}[INFO] Shutting down servers...${NC}"
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    echo -e "${GREEN}[OK] Servers stopped.${NC}"
    exit 0
}

# Set trap to cleanup on exit
trap cleanup SIGINT SIGTERM

# Start Backend
echo -e "${GREEN}[STARTING] Backend API server...${NC}"
cd backend
source $VENV_PATH/bin/activate 2>/dev/null || source venv/bin/activate
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
cd ..

# Wait for backend to start
sleep 3

# Check if backend started successfully
if ! kill -0 $BACKEND_PID 2>/dev/null; then
    echo -e "${RED}[ERROR] Backend failed to start!${NC}"
    exit 1
fi

# Start Frontend
echo -e "${GREEN}[STARTING] Frontend dev server...${NC}"
npm run dev &
FRONTEND_PID=$!

# Wait for frontend to start
sleep 3

# Check if frontend started successfully
if ! kill -0 $FRONTEND_PID 2>/dev/null; then
    echo -e "${RED}[ERROR] Frontend failed to start!${NC}"
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

echo ""
echo -e "${CYAN}╔═══════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║                  Services Started!                    ║${NC}"
echo -e "${CYAN}╠═══════════════════════════════════════════════════════╣${NC}"
echo -e "${CYAN}║  Backend API:    ${GREEN}http://localhost:8000${CYAN}                ║${NC}"
echo -e "${CYAN}║  API Docs:       ${GREEN}http://localhost:8000/api/docs${CYAN}       ║${NC}"
echo -e "${CYAN}║  Frontend:       ${GREEN}http://localhost:5173${CYAN}                ║${NC}"
echo -e "${CYAN}╠═══════════════════════════════════════════════════════╣${NC}"
echo -e "${CYAN}║  Default Login:                                       ║${NC}"
echo -e "${CYAN}║    Email: ${YELLOW}demo@gesturetalk.com${CYAN}                        ║${NC}"
echo -e "${CYAN}║    Password: ${YELLOW}demo123${CYAN}                                  ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop all servers${NC}"
echo ""

# Wait for both processes
wait $BACKEND_PID $FRONTEND_PID
