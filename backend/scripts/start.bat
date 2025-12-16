@echo off
REM Gesture Talk Backend Startup Script for Windows
REM Usage: start.bat [dev|prod|migrate|init|setup|help]

setlocal enabledelayedexpansion

REM Colors using ANSI escape codes (Windows 10+)
set "RED=[91m"
set "GREEN=[92m"
set "YELLOW=[93m"
set "BLUE=[94m"
set "NC=[0m"

REM Default values
if "%HOST%"=="" set "HOST=0.0.0.0"
if "%PORT%"=="" set "PORT=8000"
if "%WORKERS%"=="" set "WORKERS=4"
if "%LOG_LEVEL%"=="" set "LOG_LEVEL=info"

REM Change to backend root directory
cd /d "%~dp0\.."

REM Parse command
set "COMMAND=%~1"
if "%COMMAND%"=="" set "COMMAND=dev"

goto %COMMAND% 2>nul || goto unknown

:dev
call :print_banner
call :check_venv
call :check_env
call :create_directories
echo %GREEN%[+] Starting development server...%NC%
echo %BLUE%    Host: %HOST%%NC%
echo %BLUE%    Port: %PORT%%NC%
echo %BLUE%    Mode: Development (auto-reload enabled)%NC%
echo %BLUE%    Docs: http://%HOST%:%PORT%/api/docs%NC%
echo.
uvicorn main:app --host %HOST% --port %PORT% --reload --reload-dir app --log-level %LOG_LEVEL%
goto end

:prod
call :print_banner
call :check_env
call :create_directories
call :run_migrations
echo %GREEN%[+] Starting production server...%NC%
echo %BLUE%    Host: %HOST%%NC%
echo %BLUE%    Port: %PORT%%NC%
echo %BLUE%    Workers: %WORKERS%%NC%
echo %BLUE%    Mode: Production%NC%
echo.
uvicorn main:app --host %HOST% --port %PORT% --workers %WORKERS% --log-level %LOG_LEVEL%
goto end

:migrate
call :check_venv
call :run_migrations
goto end

:init
call :check_venv
call :check_env
call :create_directories
call :run_migrations
call :init_database
echo %GREEN%[+] Setup complete! Run 'start.bat dev' to start the server.%NC%
goto end

:setup
call :check_venv
call :check_env
call :create_directories
call :run_migrations
call :init_database
echo %GREEN%[+] Full setup complete!%NC%
goto end

:help
call :print_banner
echo Usage: %~nx0 [command]
echo.
echo Commands:
echo   dev       Start development server with auto-reload
echo   prod      Start production server with multiple workers
echo   migrate   Run database migrations
echo   init      Initialize database with seed data
echo   setup     Full setup: create dirs, check env, init db
echo   help      Show this help message
echo.
echo Environment variables:
echo   HOST        Server host (default: 0.0.0.0)
echo   PORT        Server port (default: 8000)
echo   WORKERS     Number of workers for production (default: 4)
echo   LOG_LEVEL   Logging level (default: info)
echo.
goto end

:unknown
echo %RED%[-] Unknown command: %COMMAND%%NC%
call :help
exit /b 1

REM ============================================
REM Helper Functions
REM ============================================

:print_banner
echo.
echo %BLUE%+=========================================================+%NC%
echo %BLUE%^|           Gesture Talk Backend Server                   ^|%NC%
echo %BLUE%^|    AI-Powered Sign Language Recognition ^& Translation   ^|%NC%
echo %BLUE%+=========================================================+%NC%
echo.
exit /b 0

:check_venv
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo %GREEN%[+] Virtual environment activated.%NC%
) else if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
    echo %GREEN%[+] Virtual environment activated.%NC%
) else (
    echo %YELLOW%[!] Virtual environment not found. Creating...%NC%
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install --upgrade pip
    pip install -r requirements.txt
    echo %GREEN%[+] Virtual environment created and dependencies installed.%NC%
)
exit /b 0

:check_env
if not exist ".env" (
    if exist ".env.example" (
        echo %YELLOW%[!] .env file not found. Copying from .env.example...%NC%
        copy .env.example .env
        echo %GREEN%[+] .env file created. Please update it with your settings.%NC%
    ) else (
        echo %RED%[-] No .env or .env.example file found!%NC%
        exit /b 1
    )
)
exit /b 0

:create_directories
echo %BLUE%[*] Creating necessary directories...%NC%
if not exist "ml_models" mkdir ml_models
if not exist "static\uploads" mkdir static\uploads
if not exist "static\audio" mkdir static\audio
if not exist "logs" mkdir logs
if not exist "data" mkdir data
echo %GREEN%[+] Directories created.%NC%
exit /b 0

:run_migrations
echo %BLUE%[*] Running database migrations...%NC%
alembic upgrade head
if %errorlevel% neq 0 (
    echo %YELLOW%[!] Migration failed or no migrations to run.%NC%
) else (
    echo %GREEN%[+] Migrations complete.%NC%
)
exit /b 0

:init_database
echo %BLUE%[*] Initializing database with seed data...%NC%
python -c "import asyncio; from app.core.database import init_db, create_tables; asyncio.run(create_tables()); asyncio.run(init_db())"
if %errorlevel% neq 0 (
    echo %YELLOW%[!] Database initialization had warnings.%NC%
) else (
    echo %GREEN%[+] Database initialized with seed data.%NC%
)
exit /b 0

:end
endlocal
