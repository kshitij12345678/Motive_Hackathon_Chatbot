#!/bin/bash

# 🎨 Streamlit Frontend Setup Script
# Sets up the Streamlit interface for Fleet Management Chatbot

echo "🎨 =================================="
echo "🚀 Setting up Streamlit Frontend"
echo "🎨 =================================="

# Check if we're in the frontend directory
if [ ! -f "streamlit_app.py" ]; then
    echo "❌ Please run this script from the frontend directory"
    exit 1
fi

echo "📦 Installing Streamlit dependencies..."

# Install streamlit in the uv environment
cd ..
uv add streamlit requests

echo "✅ Dependencies installed successfully!"

echo ""
echo "🎯 Frontend Setup Complete!"
echo ""
echo "📋 To start the frontend:"
echo "1. Make sure backend is running: ./start_chatbot.sh"
echo "2. Start frontend: uv run streamlit run frontend/streamlit_app.py"
echo ""
echo "🌍 Frontend will be available at: http://localhost:8501"
echo "🔗 Backend API at: http://localhost:8000"
echo ""
