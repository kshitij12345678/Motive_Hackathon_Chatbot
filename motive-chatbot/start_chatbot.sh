#!/bin/bash

# 🚀 Fleet Management Chatbot Startup Script
# Starts the complete chatbot server with all features

echo "🌟 =================================="
echo "🚀 Starting Fleet Management Chatbot"
echo "🌟 =================================="

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found. Please run setup_uv.sh first!"
    exit 1
fi

# Check if data files exist
if [ ! -f "../data/processed/fleet_knowledge_graph.json" ]; then
    echo "⚠️  Knowledge graph data not found. Running data setup..."
    uv run python backend/data/download_data.py
fi

echo "🔧 Starting server with uv environment..."
echo "🌍 Server will be available at: http://localhost:8000"
echo "📚 API documentation at: http://localhost:8000/docs"
echo ""
echo "💡 Use Ctrl+C to stop the server"
echo ""

# Start the server
cd backend/api
uv run python fleet_chatbot_api.py
