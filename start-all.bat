@echo off
REM Gesture Talk - Start All Services
REM This script starts both the backend and frontend servers

echo.
echo ╔═══════════════════════════════════════════════════════╗
echo ║           🤟 Gesture Talk - Full Stack 🤟             ║
echo ║    Starting Backend API and Frontend Dev Server       ║
echo ╚═══════════════════════════════════════════════════════╝
echo.

REM Check if we're in the right directory
if not exist "backend" (
    echo [ERROR] Backend directory not found!
    echo Please run this script from the frontend directory.
    pause
    exit /b 1
)

if not exist "package.json" (
    echo [ERROR] package.json not found!
    echo Please run this script from the frontend directory.
    pause
    exit /b 1
)

REM Check if backend virtual environment exists
if not exist "backend\venv\Scripts\python.exe" (
    echo [WARNING] Backend virtual environment not found.
    echo Creating virtual environment and installing dependencies...
    cd backend
    python -m venv venv
    venv\Scripts\pip install -r requirements.txt
    cd ..
    echo [OK] Backend dependencies installed.
)

REM Check if node_modules exists
if not exist "node_modules" (
    echo [WARNING] Node modules not found.
    echo Installing frontend dependencies...
    npm install
    echo [OK] Frontend dependencies installed.
)

echo.
echo [INFO] Starting Backend Server on http://localhost:8000
echo [INFO] Starting Frontend Server on http://localhost:5173
echo.
echo [TIP] Press Ctrl+C in each window to stop the servers
echo.

REM Start Backend in a new window
start "Gesture Talk Backend" cmd /k "cd backend && venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

REM Wait a moment for backend to start
timeout /t 3 /nobreak >nul

REM Start Frontend in a new window
start "Gesture Talk Frontend" cmd /k "npm run dev"

echo.
echo ╔═══════════════════════════════════════════════════════╗
echo ║                  Services Started!                    ║
echo ╠═══════════════════════════════════════════════════════╣
echo ║  Backend API:    http://localhost:8000                ║
echo ║  API Docs:       http://localhost:8000/api/docs       ║
echo ║  Frontend:       http://localhost:5173                ║
echo ╠═══════════════════════════════════════════════════════╣
echo ║  Default Login:                                       ║
echo ║    Email: demo@gesturetalk.com                        ║
echo ║    Password: demo123                                  ║
echo ╚═══════════════════════════════════════════════════════╝
echo.
echo Two new windows have been opened for the servers.
echo Close this window or press any key to exit this launcher.
echo.
pause
