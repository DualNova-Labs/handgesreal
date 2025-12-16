#!/bin/bash

# Gesture Talk Backend Startup Script
# Usage: ./scripts/start.sh [dev|prod|migrate|init]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"
WORKERS="${WORKERS:-4}"
LOG_LEVEL="${LOG_LEVEL:-info}"

# Print colored message
print_msg() {
    local color=$1
    local msg=$2
    echo -e "${color}${msg}${NC}"
}

# Print banner
print_banner() {
    echo ""
    print_msg "$BLUE" "╔═══════════════════════════════════════════════════════╗"
    print_msg "$BLUE" "║          🤟 Gesture Talk Backend Server 🤟            ║"
    print_msg "$BLUE" "║    AI-Powered Sign Language Recognition & Translation  ║"
    print_msg "$BLUE" "╚═══════════════════════════════════════════════════════╝"
    echo ""
}

# Check if virtual environment exists
check_venv() {
    if [ ! -d "venv" ] && [ ! -d ".venv" ]; then
        print_msg "$YELLOW" "⚠️  Virtual environment not found."
        print_msg "$YELLOW" "Creating virtual environment..."
        python -m venv venv
        source venv/bin/activate || source venv/Scripts/activate
        pip install --upgrade pip
        pip install -r requirements.txt
        print_msg "$GREEN" "✅ Virtual environment created and dependencies installed."
    else
        if [ -d "venv" ]; then
            source venv/bin/activate 2>/dev/null || source venv/Scripts/activate 2>/dev/null || true
        elif [ -d ".venv" ]; then
            source .venv/bin/activate 2>/dev/null || source .venv/Scripts/activate 2>/dev/null || true
        fi
    fi
}

# Check if .env file exists
check_env() {
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            print_msg "$YELLOW" "⚠️  .env file not found. Copying from .env.example..."
            cp .env.example .env
            print_msg "$GREEN" "✅ .env file created. Please update it with your settings."
        else
            print_msg "$RED" "❌ No .env or .env.example file found!"
            exit 1
        fi
    fi
}

# Create necessary directories
create_directories() {
    print_msg "$BLUE" "📁 Creating necessary directories..."
    mkdir -p ml_models
    mkdir -p static/uploads
    mkdir -p static/audio
    mkdir -p logs
    mkdir -p data
    print_msg "$GREEN" "✅ Directories created."
}

# Run database migrations
run_migrations() {
    print_msg "$BLUE" "🗄️  Running database migrations..."
    alembic upgrade head
    print_msg "$GREEN" "✅ Migrations complete."
}

# Initialize database with seed data
init_database() {
    print_msg "$BLUE" "🌱 Initializing database with seed data..."
    python -c "
import asyncio
from app.core.database import init_db, create_tables

async def setup():
    await create_tables()
    await init_db()

asyncio.run(setup())
"
    print_msg "$GREEN" "✅ Database initialized with seed data."
}

# Start development server
start_dev() {
    print_banner
    print_msg "$GREEN" "🚀 Starting development server..."
    print_msg "$BLUE" "   Host: $HOST"
    print_msg "$BLUE" "   Port: $PORT"
    print_msg "$BLUE" "   Mode: Development (auto-reload enabled)"
    print_msg "$BLUE" "   Docs: http://$HOST:$PORT/api/docs"
    echo ""

    uvicorn main:app \
        --host "$HOST" \
        --port "$PORT" \
        --reload \
        --reload-dir app \
        --log-level "$LOG_LEVEL"
}

# Start production server
start_prod() {
    print_banner
    print_msg "$GREEN" "🚀 Starting production server..."
    print_msg "$BLUE" "   Host: $HOST"
    print_msg "$BLUE" "   Port: $PORT"
    print_msg "$BLUE" "   Workers: $WORKERS"
    print_msg "$BLUE" "   Mode: Production"
    echo ""

    # Run migrations before starting
    run_migrations

    # Start with gunicorn and uvicorn workers
    if command -v gunicorn &> /dev/null; then
        gunicorn main:app \
            --bind "$HOST:$PORT" \
            --workers "$WORKERS" \
            --worker-class uvicorn.workers.UvicornWorker \
            --access-logfile - \
            --error-logfile - \
            --log-level "$LOG_LEVEL"
    else
        # Fallback to uvicorn with multiple workers
        uvicorn main:app \
            --host "$HOST" \
            --port "$PORT" \
            --workers "$WORKERS" \
            --log-level "$LOG_LEVEL"
    fi
}

# Show help
show_help() {
    print_banner
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  dev       Start development server with auto-reload"
    echo "  prod      Start production server with multiple workers"
    echo "  migrate   Run database migrations"
    echo "  init      Initialize database with seed data"
    echo "  setup     Full setup: create dirs, check env, init db"
    echo "  help      Show this help message"
    echo ""
    echo "Environment variables:"
    echo "  HOST        Server host (default: 0.0.0.0)"
    echo "  PORT        Server port (default: 8000)"
    echo "  WORKERS     Number of workers for production (default: 4)"
    echo "  LOG_LEVEL   Logging level (default: info)"
    echo ""
}

# Main script
main() {
    # Change to script directory's parent (backend root)
    cd "$(dirname "$0")/.."

    case "${1:-dev}" in
        dev)
            check_venv
            check_env
            create_directories
            start_dev
            ;;
        prod)
            check_env
            create_directories
            start_prod
            ;;
        migrate)
            check_venv
            run_migrations
            ;;
        init)
            check_venv
            check_env
            create_directories
            run_migrations
            init_database
            print_msg "$GREEN" "🎉 Setup complete! Run './scripts/start.sh dev' to start the server."
            ;;
        setup)
            check_venv
            check_env
            create_directories
            run_migrations
            init_database
            print_msg "$GREEN" "🎉 Full setup complete!"
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            print_msg "$RED" "❌ Unknown command: $1"
            show_help
            exit 1
            ;;
    esac
}

main "$@"
