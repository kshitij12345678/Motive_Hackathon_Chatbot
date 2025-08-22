# 🚚 Motive Hackathon Chatbot

**Motiverse AI 2025 Hackathon Project** - An intelligent fleet management chatbot powered by RAG (Retrieval-Augmented Generation) technology.

## 🌟 Overview

This project implements a state-of-the-art chatbot for fleet managers using Motive's real-world data. The system combines advanced vector search, BM25 retrieval, and AWS Bedrock's language models to provide accurate, contextual answers about fleet management topics.

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- AWS Account with Bedrock access
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/kshitij12345678/Motive_Hackathon_Chatbot.git
cd Motive_Hackathon_Chatbot
```

### 2. Environment Setup

```bash
# Navigate to the chatbot directory
cd motive-chatbot

# Copy the example environment file
cp example.env .env

# Edit the .env file with your AWS credentials
nano .env  # or use your preferred editor
```

### 3. Configure AWS Credentials

Edit the `.env` file with your actual AWS credentials:

```env
# AWS Configuration
AWS_ACCESS_KEY_ID=your_actual_aws_access_key
AWS_SECRET_ACCESS_KEY=your_actual_aws_secret_key
AWS_REGION=us-east-1
AWS_BUCKET=your-s3-bucket-name

# LLM Configuration
CLAUDE_MODEL_ID=us.anthropic.claude-3-5-sonnet-20241022-v2:0
NOVA_MODEL_ID=us.amazon.nova-pro-v1:0

# RAG Configuration
CHUNK_SIZE=512
CHUNK_OVERLAP=50
TOP_K_RETRIEVAL=10
```

### 4. Install Dependencies

```bash
# Make setup script executable
chmod +x setup_uv.sh

# Run setup script (installs UV and dependencies)
./setup_uv.sh
```

### 5. Download and Prepare Data

```bash
# Download Motive fleet data
.venv/bin/python backend/data/download_data.py

# Test the RAG system
.venv/bin/python backend/rag/fleet_rag.py
```

## 📁 Project Structure

```
Motive_Hackathon_Chatbot/
├── README.md                          # This file
├── .gitignore                         # Git ignore rules
├── data/                              # Processed data files
│   ├── raw/
│   │   └── web_content.txt
│   └── processed/
│       └── web_content_processed.json
├── motive-chatbot/                    # Main chatbot application
│   ├── README.md                      # Detailed project documentation
│   ├── QUICKSTART.md                  # Quick setup guide
│   ├── setup_uv.sh                   # Automated setup script
│   ├── example.env                    # Environment template
│   ├── .env                          # Your actual credentials (not tracked)
│   ├── backend/
│   │   ├── api/                      # API endpoints
│   │   ├── data/                     # Data processing scripts
│   │   │   └── download_data.py
│   │   └── rag/                      # RAG system implementation
│   │       ├── fleet_rag.py         # Main RAG system
│   │       └── fleet_rag_clean.py   # Cleaned version
│   ├── frontend/                     # Frontend application
│   ├── config/                       # Configuration files
│   └── data/                         # Local data storage
└── *.pdf                            # Hackathon documentation
```

## 🛠 AWS Setup Requirements

### 1. AWS Bedrock Access

Ensure your AWS account has access to:
- Claude 3.5 Sonnet model
- Amazon Nova Pro model

### 2. IAM Permissions

Your AWS credentials need permissions for:
- Bedrock model access
- S3 bucket access (if using)

### 3. Model Availability

Check model availability in your region:
```bash
aws bedrock list-foundation-models --region us-east-1
```

## 🧠 Features

- **Real Motive Data**: 1,983 documents from Motive's website
- **Hybrid Search**: Vector similarity + BM25 retrieval
- **Multiple LLMs**: Support for Claude and Nova models
- **Fast Performance**: FAISS optimization for sub-100ms search
- **Fleet Focus**: ELD compliance, safety, maintenance, fuel management

## 📊 Key Statistics

- **1,983 documents** processed
- **1.4M+ words** of fleet management content
- **85%+ accuracy** with hybrid search approach
- **<100ms** average query response time

## 🔧 Usage Example

```python
from backend.rag.fleet_rag import FleetRAGSystem

# Initialize the RAG system
rag = FleetRAGSystem()
rag.load_data()
rag.build_index()

# Query the system
results = rag.search("ELD compliance requirements")
context = rag.get_context_for_query("vehicle maintenance tracking")

# Generate response with LLM
response = rag.generate_response("How do I track driver hours?")
print(response)
```

## 🔒 Security Notes

- **Never commit real AWS credentials** to version control
- Always use the `.env` file for sensitive data
- The `.env` file is automatically ignored by git
- Use the `example.env` as a template for team members

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Ensure `.env` is not committed
5. Submit a pull request

## 📚 Documentation

- [Detailed Project Documentation](motive-chatbot/README.md)
- [Quick Start Guide](motive-chatbot/QUICKSTART.md)
- [GitHub Documentation](motive-chatbot/README_GITHUB.md)

## 🏆 Hackathon Context

This project was developed for the **Motiverse AI 2025 Hackathon** at IIT Hyderabad. It demonstrates practical application of RAG technology for real-world fleet management challenges.

## 📄 License

This project is developed as part of the Motiverse AI 2025 Hackathon.

---

**Ready to revolutionize fleet management with AI!** 🚛✨
