#!/bin/bash

echo "Starting backend..."
python3 -m uvicorn backend.main:app --reload --port 8085 &
BACKEND_PID=$!

echo "Starting frontend..."
sleep 2
python3 -m streamlit run frontend/app.py &
FRONTEND_PID=$!

echo ""
echo "Running at http://localhost:8501"
echo "Press Ctrl+C to stop"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT
wait
