#!/bin/bash

echo "🚚 Setting up Motive Fleet Management Chatbot with UV"
echo "===================================================="

# Create uv virtual environment
echo "📦 Creating uv virtual environment..."
uv venv

# Install dependencies with uv (much faster!)
echo "⬇️  Installing dependencies with uv..."
echo "Installing core packages..."
uv pip install boto3 python-dotenv requests tqdm

echo "Installing ML packages..."
uv pip install numpy pandas

echo "Installing sentence transformers and RAG components..."
uv pip install sentence-transformers faiss-cpu rank-bm25

echo "Installing web framework packages..."
uv pip install fastapi streamlit uvicorn

# Create data directories
echo "📁 Creating data directories..."
mkdir -p data/raw data/processed

echo "✅ Setup complete!"
echo ""
echo "🚀 Next steps:"
echo "1. Run: source .venv/bin/activate"
echo "2. Download data: python backend/data/download_data.py"
echo "3. Test RAG: python backend/rag/fleet_rag.py"
echo ""
echo "💡 UV Benefits:"
echo "   - 10-100x faster installations"
echo "   - Better dependency resolution"
echo "   - Compatible with Python 3.13"
