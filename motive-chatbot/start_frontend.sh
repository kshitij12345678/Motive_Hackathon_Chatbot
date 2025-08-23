#!/bin/bash

# 🎨 Start Streamlit Frontend for Fleet Management Chatbot
# Launches the Streamlit interface connected to the FastAPI backend

echo "🎨 =================================="
echo "🚀 Starting Streamlit Frontend"
echo "🎨 =================================="

# Check if backend is running
echo "🔍 Checking backend status..."
if curl -s http://localhost:8000/docs > /dev/null; then
    echo "✅ Backend is running on port 8000"
else
    echo "⚠️  Backend not detected on port 8000"
    echo "💡 Start backend first: ./start_chatbot.sh"
    echo ""
    read -p "Continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "👋 Exiting. Start backend first!"
        exit 1
    fi
fi

echo "🌍 Starting Streamlit on port 8501..."
echo "📱 Frontend URL: http://localhost:8501"
echo "🔗 Backend API: http://localhost:8000"
echo ""
echo "💡 Use Ctrl+C to stop the frontend"
echo ""

# Start Streamlit
uv run streamlit run frontend/streamlit_app.py --server.port 8501 --server.address 0.0.0.0
