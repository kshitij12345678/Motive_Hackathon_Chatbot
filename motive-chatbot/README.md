# Fleet Management Chatbot

A complete multi-turn conversational AI system for fleet management with advanced features including Knowledge Graph integration, RAG (Retrieval-Augmented Generation), dynamic persona selection, and conversational memory.

## 🌟 Features

### Core Functionality
- **Multi-turn Conversations**: Natural conversation flow with context preservation
- **Knowledge Graph Integration**: 19,569+ fleet entities with relationship mapping
- **RAG System**: Semantic + keyword search across 1,983+ documents
- **LLM Pipeline**: AWS Bedrock integration (Claude 3.5 Sonnet + Nova Pro)

### Advanced Features
- **Dynamic Persona Selection**: 6 specialized personas (Technical Expert, Safety Officer, etc.)
- **Confidence Scoring**: Multi-factor confidence calculation for responses
- **Multi-hop Reasoning**: Complex queries across knowledge graph relationships
- **Conversational Memory**: Session-based context tracking and management

## 🚀 Quick Start

### 1. Setup Environment
```bash
# Run the setup script
./setup_uv.sh
```

### 2. Configure AWS Credentials
Edit `.env` file with your AWS Bedrock credentials:
```bash
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_DEFAULT_REGION=us-east-1
```

### 3. Download Data
```bash
# Download and setup data files
uv run python backend/data/download_data.py
```

### 4. Start Server
```bash
# Start the chatbot server
./start_chatbot.sh
```

### 5. Test the System
```bash
# Run test client
uv run python test_client.py
```

## 📁 Project Structure

```
motive-chatbot/
├── backend/
│   ├── api/
│   │   └── fleet_chatbot_api.py      # FastAPI server
│   ├── data/
│   │   └── download_data.py          # Data setup script
│   ├── rag/
│   │   ├── fleet_rag.py             # RAG system
│   │   └── fleet_rag_clean.py       # Clean RAG implementation
│   └── complete_chatbot_system.py    # Main chatbot system
├── config/
│   └── config.py                     # Configuration settings
├── data/
│   ├── processed/                    # Processed data files
│   └── raw/                         # Raw data files
├── frontend/                         # Frontend components (future)
├── .env                             # Environment variables
├── pyproject.toml                   # Project dependencies
├── setup_uv.sh                      # Setup script
├── start_chatbot.sh                 # Server startup script
└── test_client.py                   # Test client
```

## 🔧 API Usage

### Chat Endpoint
```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What vehicles are in our fleet?",
    "session_id": "test_session",
    "user_id": "user_123"
  }'
```

### Response Format
```json
{
  "response": "Our fleet consists of...",
  "confidence": 0.85,
  "persona": "Technical Expert",
  "session_id": "test_session",
  "response_time": 1.23,
  "context_used": {
    "kg_entities": 15,
    "rag_documents": 3,
    "reasoning_steps": 2
  }
}
```

## 🎯 System Architecture

### 12-Step Processing Pipeline
1. **Request Reception**: Receive user query and session info
2. **Session Management**: Load/create conversation session
3. **Query Processing**: Parse and analyze user intent
4. **Persona Detection**: Select appropriate AI persona
5. **Knowledge Graph Query**: Extract relevant entities and relationships
6. **RAG Document Retrieval**: Find relevant documents
7. **Context Integration**: Combine KG and RAG results
8. **LLM Query Decomposition**: Break down complex queries
9. **Multi-hop Reasoning**: Perform graph traversal for complex queries
10. **Response Generation**: Generate multiple response candidates
11. **Confidence Scoring**: Calculate response confidence
12. **Response Selection**: Choose best response and format output

### Component Integration
- **Knowledge Graph**: NetworkX-based graph with 19,569 nodes, 6,171 edges
- **RAG System**: Hybrid semantic + keyword search
- **LLM Integration**: AWS Bedrock with Claude and Nova models
- **Memory System**: Session-based conversation tracking
- **Persona System**: Dynamic persona selection based on query type

## 🔍 Advanced Features

### Dynamic Persona Selection
- **Technical Expert**: Vehicle specifications and technical issues
- **Safety Officer**: Safety protocols and compliance
- **Operations Manager**: Fleet operations and logistics
- **Maintenance Specialist**: Vehicle maintenance and repairs
- **Fuel Analyst**: Fuel consumption and cost optimization
- **Route Planner**: Route optimization and planning

### Confidence Scoring
Multi-factor confidence calculation based on:
- RAG relevance score (30%)
- Knowledge graph coverage (25%)
- LLM certainty indicators (30%)
- Context coherence (15%)

### Multi-hop Reasoning
Supports complex queries requiring multiple knowledge graph traversals:
- "Show me all vehicles driven by John that had maintenance issues"
- "What routes are affected by vehicles needing fuel optimization?"

## 🛠️ Development

### Requirements
- Python 3.8+
- uv package manager
- AWS Bedrock access
- 4GB+ RAM for embeddings

### Environment Setup
```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Setup project
./setup_uv.sh

# Configure environment
cp .env.example .env
# Edit .env with your credentials
```

### Testing
```bash
# Run test client
uv run python test_client.py

# Manual testing
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "Hello", "session_id": "test"}'
```

## 📊 Performance

- **Response Time**: ~1-3 seconds average
- **Knowledge Graph**: 19,569 nodes, 6,171 edges
- **RAG Corpus**: 1,983 documents
- **Embedding Model**: sentence-transformers/all-MiniLM-L6-v2
- **Memory Usage**: ~2GB for full system
- **Concurrent Sessions**: Supports multiple users

## 🔐 Security

- Environment variable configuration
- AWS IAM-based access control
- Session-based conversation isolation
- Input validation and sanitization
- CORS middleware for API security

## 📈 Monitoring

### API Endpoints
- `GET /health` - Health check
- `POST /chat` - Main chat interface
- `GET /docs` - API documentation
- `GET /metrics` - System metrics (future)

### Logging
Comprehensive logging at INFO level:
- Request/response logging
- Performance metrics
- Error tracking
- Session management

## 🚀 Deployment

### Local Development
```bash
./start_chatbot.sh
```

### Production Deployment
1. Configure production AWS credentials
2. Set up reverse proxy (nginx)
3. Configure SSL certificates
4. Set up monitoring and logging
5. Scale with container orchestration

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Make changes
4. Test thoroughly
5. Submit pull request

## 📄 License

This project is part of the Motive Hackathon 2025.

## 🆘 Support

For issues and questions:
1. Check the documentation
2. Run test client for debugging
3. Check server logs
4. Verify AWS credentials and permissions

---

**Built for Motive Hackathon 2025 - Fleet Management Excellence** 🚛✨
