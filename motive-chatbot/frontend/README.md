# 🎨 Streamlit Frontend for Fleet Management Chatbot

A beautiful and interactive web interface for testing your advanced fleet management chatbot with all features visible.

## 🌟 Features

### 🎯 **Interactive Chat Interface**
- Real-time conversation with your AI chatbot
- Multi-turn conversation support
- Message history preservation
- Clean, modern UI design

### 📊 **Advanced Feature Visualization**
- **Confidence Scoring**: See AI confidence for each response
- **Dynamic Personas**: View which AI persona responded (6 types)
- **Response Time**: Monitor API performance
- **Context Details**: Inspect Knowledge Graph and RAG usage

### 🔧 **Developer Tools**
- Backend connection status monitoring
- Session management and tracking
- Sample query suggestions
- Conversation clearing functionality

### 📱 **User Experience**
- Mobile-responsive design
- Sidebar with system information
- Real-time backend status checks
- Error handling and user feedback

## 🚀 Quick Start

### 1. **Start Backend First**
```bash
# In the main directory
./start_chatbot.sh
```

### 2. **Start Frontend**
```bash
# Start Streamlit interface
./start_frontend.sh
```

### 3. **Access Interface**
- **Frontend**: http://localhost:8501
- **Backend API**: http://localhost:8000

## 🎮 How to Use

### **Basic Chat**
1. Type your question in the chat input
2. Press Enter or click Send
3. Watch the AI respond with full metadata

### **Advanced Features**
- **Confidence Score**: See how confident the AI is (0.0-1.0)
- **Persona Selection**: View which expert persona responded
- **Response Time**: Monitor API performance
- **Context Details**: Expand to see Knowledge Graph and RAG data used

### **Sample Queries**
Try these to test different features:
- "What vehicles are in our fleet?" (Knowledge Graph)
- "Show me maintenance records" (RAG System)
- "What are safety protocols?" (Document Retrieval)
- "How to optimize fuel consumption?" (Multi-hop Reasoning)
- "Tell me about route planning" (Persona Selection)

## 📊 Interface Sections

### **Left Sidebar**
- **🔧 Configuration**: Backend status and connection
- **📊 Session Info**: Current session details and query count
- **🎯 AI Features**: List of all active AI capabilities
- **💡 Sample Queries**: Quick-click query suggestions
- **🗑️ Clear Conversation**: Reset chat and start fresh

### **Main Chat Area**
- **💬 Chat Interface**: Real-time conversation
- **👤 User Messages**: Your queries with timestamps
- **🤖 AI Responses**: AI responses with detailed metadata
- **📊 Response Details**: Expandable section with:
  - Confidence score
  - Selected persona
  - Response time
  - Context data (JSON format)

## 🔧 Technical Details

### **API Integration**
- Connects to FastAPI backend on `localhost:8000`
- Uses `/chat` endpoint for conversations
- Handles timeouts and error responses
- Real-time backend health monitoring

### **Session Management**
- Unique session ID generation
- Conversation history tracking
- Multi-turn context preservation
- Session statistics and metrics

### **Error Handling**
- Backend offline detection
- API timeout handling
- Error message display
- Connection retry suggestions

## 🎯 Advanced Features Demo

### **Confidence Scoring**
Each response shows:
- Numerical confidence (0.85 = 85% confident)
- Color-coded confidence levels
- Metadata about calculation factors

### **Dynamic Personas**
Watch as different AI experts respond:
- 🔧 **Technical Expert**: Vehicle specifications
- 🛡️ **Safety Officer**: Safety protocols
- 📊 **Operations Manager**: Fleet operations
- 🔨 **Maintenance Specialist**: Repairs and maintenance
- ⛽ **Fuel Analyst**: Fuel optimization
- 🗺️ **Route Planner**: Route optimization

### **Context Inspection**
Expand response details to see:
- Knowledge Graph entities used
- RAG documents retrieved
- Reasoning steps performed
- Processing time breakdown

## 🛠️ Customization

### **Styling**
Modify `streamlit_app.py` to customize:
- Color schemes and themes
- Layout and component arrangement
- Sidebar content and organization
- Chat message formatting

### **Features**
Add new functionality:
- Export conversation history
- Save favorite responses
- Custom query templates
- Advanced filtering options

## 📱 Screenshots

```
🚛 Motive Fleet Management Chatbot
Advanced AI Assistant with Knowledge Graph, RAG, and Multi-turn Conversations

[Sidebar]                    [Main Chat]
🔧 Configuration            💬 Chat Interface
✅ Backend Connected         
                            👤 User: What vehicles are in our fleet?
📊 Session Info             
Session ID: abc123...        🤖 Assistant: Our fleet consists of...
Total Queries: 5             
                            📊 Response Details ▼
🎯 AI Features               Confidence Score: 0.87
✅ 🧠 Multi-turn Memory      🎭 Persona: Technical Expert
✅ 🌐 Knowledge Graph        ⏱️ Response Time: 1.23s
✅ 📚 RAG System            Context: {"kg_entities": 15, ...}
...
```

## 🚀 Production Deployment

For production use:
1. Configure proper CORS settings
2. Add authentication if needed
3. Set up HTTPS/SSL
4. Configure environment variables
5. Add monitoring and logging

## 🆘 Troubleshooting

### **Backend Not Connected**
- Ensure backend is running: `./start_chatbot.sh`
- Check port 8000 is available
- Verify AWS credentials in `.env`

### **Slow Responses**
- Check backend logs for performance issues
- Monitor Knowledge Graph loading time
- Verify RAG embedding generation

### **Frontend Errors**
- Restart Streamlit: `./start_frontend.sh`
- Check browser console for errors
- Verify dependencies: `uv sync`

---

**🎉 Enjoy testing your advanced Fleet Management Chatbot!** 🚛✨
