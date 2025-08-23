#!/bin/bash

# 🚀 Complete Fleet Management Chatbot Setup Script
# Automated setup for uv environment and dependencies

echo "🌟 =================================="
echo "🚀 Fleet Management Chatbot Setup"
echo "🌟 =================================="

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "❌ uv not found. Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
    echo "✅ uv installed successfully!"
fi

echo "📦 Setting up Python environment..."

# Create virtual environment with uv
uv venv

echo "📥 Installing dependencies..."

# Install all dependencies
uv add fastapi uvicorn
uv add boto3 
uv add sentence-transformers
uv add networkx
uv add rank-bm25
uv add numpy
uv add python-multipart
uv add python-dotenv

echo "🔧 Setting up environment configuration..."

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚙️ Creating .env file..."
    cat > .env << EOF
# AWS Configuration for Bedrock LLM
AWS_ACCESS_KEY_ID=your_aws_access_key_here
AWS_SECRET_ACCESS_KEY=your_aws_secret_key_here
AWS_DEFAULT_REGION=us-east-1

# LLM Configuration
PRIMARY_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
SECONDARY_MODEL_ID=amazon.nova-pro-v1:0
MAX_TOKENS=4000
TEMPERATURE=0.7

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=True

# Data Paths
KNOWLEDGE_GRAPH_PATH=../data/processed/fleet_knowledge_graph.json
RAG_DATA_PATH=../data/processed/web_content_processed.json

# Logging
LOG_LEVEL=INFO
EOF
    echo "📝 .env file created. Please update with your AWS credentials!"
else
    echo "✅ .env file already exists"
fi

echo "📊 Creating data directories..."
mkdir -p data/raw
mkdir -p data/processed

echo "🔍 Checking for data files..."
if [ ! -f "../data/processed/fleet_knowledge_graph.json" ]; then
    echo "⚠️  Knowledge graph data not found. Please run data download script."
fi

if [ ! -f "../data/processed/web_content_processed.json" ]; then
    echo "⚠️  RAG data not found. Please run data download script."
fi

echo ""
echo "🎉 =================================="
echo "✅ Setup completed successfully!"
echo "🎉 =================================="
echo ""
echo "📋 Next steps:"
echo "1. Update .env file with your AWS credentials"
echo "2. Run data download: uv run python backend/data/download_data.py"
echo "3. Start the server: uv run python backend/api/fleet_chatbot_api.py"
echo ""
echo "🌍 Server will be available at: http://localhost:8000"
echo "📚 API documentation at: http://localhost:8000/docs"
echo ""
