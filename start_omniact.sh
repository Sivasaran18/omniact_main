#!/usr/bin/env bash
# ==============================================================================
# OMNIACT — Intelligence Beyond Answers.
# Premium Agentic AI Localhost Workspace Launcher
# Starts the FastAPI Agent Backend and Vite React Frontend
# ==============================================================================

set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "================================================================="
echo "   ✦ OMNIACT — INTELLIGENCE BEYOND ANSWERS."
echo "   Autonomous Agentic AI Workspace"
echo "================================================================="

# 1. Check Python Virtual Environment
if [ -d ".venv" ]; then
    echo "✓ Activating Python virtual environment (.venv)..."
    source .venv/bin/activate
elif [ -d "venv" ]; then
    echo "✓ Activating Python virtual environment (venv)..."
    source venv/bin/activate
else
    echo "⚠️ No .venv found! Creating virtual environment..."
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
fi

# 2. Check Ollama Connectivity
OLLAMA_URL="${OLLAMA_BASE_URL:-http://localhost:11434}"
echo "✓ Checking Ollama connection at $OLLAMA_URL..."
if curl -s "$OLLAMA_URL/api/tags" > /dev/null 2>&1; then
    echo "✓ Ollama is online."
else
    echo "⚠️ Warning: Ollama does not appear to be running on $OLLAMA_URL."
    echo "  Please start the Ollama application or run 'ollama serve' in another terminal."
fi

# 3. Check Frontend Dependencies
if [ ! -d "frontend/node_modules" ]; then
    echo "✓ Installing frontend dependencies (one-time setup)..."
    cd frontend && npm install && cd ..
fi

# 4. Cleanup on Exit
BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
    echo ""
    echo "Shutting down OMNIACT services cleanly..."
    if [ -n "$BACKEND_PID" ]; then
        kill "$BACKEND_PID" 2>/dev/null || true
    fi
    if [ -n "$FRONTEND_PID" ]; then
        kill "$FRONTEND_PID" 2>/dev/null || true
    fi
    echo "OMNIACT services stopped. Goodbye!"
    exit 0
}

trap cleanup SIGINT SIGTERM EXIT

# 5. Start Python FastAPI Backend on Port 8000
echo "✓ Starting OMNIACT Backend API on http://127.0.0.1:8000..."
export OMNIACT_TIMEZONE="${OMNIACT_TIMEZONE:-Asia/Kolkata}"
uvicorn api:app --host 0.0.0.0 --port 8000 --log-level warning &
BACKEND_PID=$!

# Wait for backend to be ready
sleep 1.5

# 6. Start Vite Frontend on Port 3000
echo "✓ Starting OMNIACT Frontend on http://localhost:3000..."
cd frontend
npm run dev -- --host 127.0.0.1 --port 3000 &
FRONTEND_PID=$!
cd ..

sleep 2

echo ""
echo "================================================================="
echo "   ✨ OMNIACT IS READY & RUNNING!"
echo "   Intelligence Beyond Answers."
echo "================================================================="
echo "   🌐 Web Application     : http://localhost:3000"
echo "   📡 Backend API         : http://127.0.0.1:8000"
echo "   ⏰ Autonomous Scheduler: Active (${OMNIACT_TIMEZONE})"
echo "   🧠 Local AI Model      : ${OLLAMA_MODEL:-qwen3:8b}"
echo "================================================================="
echo "   Press Ctrl+C at any time to stop both services."
echo ""

# Wait for background processes
wait "$BACKEND_PID" "$FRONTEND_PID"

