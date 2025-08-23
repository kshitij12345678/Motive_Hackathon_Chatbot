# 🚀 Fleet Management Chatbot - Quick Start Guide

Get your complete fleet management chatbot running in under 5 minutes!

## ⚡ Super Quick Start

```bash
# 1. Setup everything
./setup_uv.sh

# 2. Configure AWS (edit .env file)
# Add your AWS credentials to .env

# 3. Start the chatbot
./start_chatbot.sh
```

That's it! Your chatbot is running at `http://localhost:8000`

## 📋 Step-by-Step Guide

### 1. 🔧 Environment Setup
```bash
# Make scripts executable (if needed)
chmod +x setup_uv.sh start_chatbot.sh

# Run setup script
./setup_uv.sh
```

This installs all dependencies and creates the environment.

### 2. ⚙️ Configure AWS Credentials
Edit the `.env` file with your AWS Bedrock credentials:
```bash
# Open .env file
nano .env

# Add your credentials:
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
AWS_DEFAULT_REGION=us-east-1
```

### 3. 📊 Setup Data
```bash
# Download and setup data files
uv run python backend/data/download_data.py
```

### 4. 🚀 Start Server
```bash
# Start the chatbot server
./start_chatbot.sh
```

Your server will start at:
- **API**: http://localhost:8000
- **Documentation**: http://localhost:8000/docs

## 🧪 Test Your Chatbot

### Option 1: Use Test Client
```bash
# Run interactive test client
uv run python test_client.py
```

### Option 2: Use curl
```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What vehicles are in our fleet?",
    "session_id": "test_session"
  }'
```

### Option 3: Use Browser
Visit http://localhost:8000/docs for interactive API testing

## 💬 Example Conversations

Try these queries to test all features:

1. **Fleet Overview**: "What vehicles are available in our fleet?"
2. **Maintenance**: "Show me maintenance records for vehicle VEHICLE_001"  
3. **Safety**: "What are the safety protocols for drivers?"
4. **Fuel Management**: "How can we optimize fuel consumption?"
5. **Route Planning**: "Tell me about route planning best practices"

## 🔍 What You Get

✅ **Multi-turn Conversations** - Natural chat with memory  
✅ **Knowledge Graph** - 19,569+ fleet entities  
✅ **RAG System** - 1,983+ documents  
✅ **6 AI Personas** - Specialized responses  
✅ **Confidence Scoring** - Response quality metrics  
✅ **AWS Bedrock LLM** - Claude + Nova models  

## 🛠️ Troubleshooting

### Server Won't Start
```bash
# Check if port 8000 is free
lsof -i :8000

# Kill any process using port 8000
kill -9 $(lsof -t -i:8000)

# Try starting again
./start_chatbot.sh
```

### AWS Credentials Error
```bash
# Verify your .env file
cat .env

# Test AWS access
aws bedrock list-foundation-models --region us-east-1
```

### Data Files Missing
```bash
# Re-run data setup
uv run python backend/data/download_data.py

# Check if files exist
ls -la ../data/processed/
```

### Dependencies Error
```bash
# Re-run setup
./setup_uv.sh

# Check uv installation
uv --version
```

## 📁 Project Structure
```
motive-chatbot/
├── setup_uv.sh              # 🔧 Setup script
├── start_chatbot.sh          # 🚀 Start script  
├── test_client.py            # 🧪 Test client
├── .env                      # ⚙️ Configuration
├── backend/
│   ├── api/fleet_chatbot_api.py      # 🌐 API server
│   ├── complete_chatbot_system.py    # 🤖 Main system
│   └── data/download_data.py         # 📊 Data setup
└── data/processed/           # 📁 Data files
```

## 🎯 Next Steps

Once running, you can:
1. **Integrate** with your existing fleet management system
2. **Customize** personas and responses
3. **Add** new data sources
4. **Deploy** to production
5. **Scale** with containerization

## 🆘 Need Help?

1. **Check logs** - Server outputs detailed logs
2. **API docs** - Visit http://localhost:8000/docs  
3. **Test client** - Use `uv run python test_client.py`
4. **Verify setup** - Re-run `./setup_uv.sh`

---

**🎉 You're ready to chat with your Fleet Management AI!** 

Visit http://localhost:8000/docs to start exploring the API.
