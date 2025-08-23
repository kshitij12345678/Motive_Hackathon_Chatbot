import streamlit as st
import requests
import json
import uuid
from datetime import datetime
import time

# Configure Streamlit page
st.set_page_config(
    page_title="Motive Fleet Management Chatbot",
    page_icon="🚛",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Backend API configuration
API_BASE_URL = "http://localhost:8000"

def initialize_session_state():
    """Initialize session state variables"""
    if 'session_id' not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if 'conversation_history' not in st.session_state:
        st.session_state.conversation_history = []
    if 'total_queries' not in st.session_state:
        st.session_state.total_queries = 0

def check_backend_status():
    """Check if backend is running"""
    try:
        response = requests.get(f"{API_BASE_URL}/docs", timeout=5)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False

def send_message(query: str, session_id: str):
    """Send message to chatbot backend"""
    try:
        payload = {
            "query": query,
            "session_id": session_id,
            "user_id": "streamlit_user"
        }
        
        response = requests.post(
            f"{API_BASE_URL}/chat",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {
                "error": f"API Error: {response.status_code}",
                "detail": response.text
            }
    except requests.exceptions.RequestException as e:
        return {
            "error": f"Connection Error: {str(e)}",
            "detail": "Make sure the backend server is running on localhost:8000"
        }

def display_message(role: str, content: str, metadata: dict = None):
    """Display a chat message with styling"""
    if role == "user":
        with st.chat_message("user", avatar="👤"):
            st.write(content)
    else:
        with st.chat_message("assistant", avatar="🤖"):
            st.write(content)
            
            # Display enhanced metadata if available
            if metadata:
                with st.expander("📊 Enhanced Response Details", expanded=False):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        if "confidence" in metadata:
                            confidence = metadata["confidence"]
                            st.metric("Confidence Score", f"{confidence:.2f}")
                        
                        if "persona" in metadata:
                            st.info(f"🎭 **Persona**: {metadata['persona']}")
                        
                        if "response_time" in metadata:
                            st.success(f"⏱️ **Response Time**: {metadata['response_time']:.2f}s")
                    
                    with col2:
                        if "processing_metadata" in metadata:
                            proc_meta = metadata["processing_metadata"]
                            if "selected_variants" in proc_meta:
                                st.info(f"🎯 **Selected Variants**: {proc_meta['selected_variants']}")
                            if "total_variants" in proc_meta:
                                st.metric("Total Variants", proc_meta['total_variants'])
                            if "reasoning" in proc_meta:
                                st.text_area("🧠 **Selection Reasoning**", proc_meta['reasoning'], height=60)
                    
                    with col3:
                        if "rag_sources" in metadata:
                            st.metric("RAG Sources", metadata["rag_sources"])
                        if "kg_relationships" in metadata:
                            st.metric("KG Relationships", metadata["kg_relationships"])
                        if "entities_found" in metadata and metadata["entities_found"]:
                            st.write("🏷️ **Entities Found**:")
                            st.write(", ".join(metadata["entities_found"][:5]))
                            
                    # Show subqueries if available
                    if "processing_metadata" in metadata and "subqueries" in metadata["processing_metadata"]:
                        st.write("🔍 **Sub-queries Generated**:")
                        for i, subq in enumerate(metadata["processing_metadata"]["subqueries"], 1):
                            st.write(f"{i}. {subq}")

def main():
    """Main Streamlit application"""
    initialize_session_state()
    
    # Header
    st.title("🚛 Motive Fleet Management Chatbot")
    st.markdown("**Advanced AI Assistant with Knowledge Graph, RAG, and Multi-turn Conversations**")
    
    # Sidebar
    with st.sidebar:
        st.header("🔧 Configuration")
        
        # Backend status
        backend_online = check_backend_status()
        if backend_online:
            st.success("✅ Backend Connected")
        else:
            st.error("❌ Backend Offline")
            st.warning("Start backend: `./start_chatbot.sh`")
            st.stop()
        
        # Session info
        st.subheader("📊 Session Info")
        st.info(f"**Session ID**: {st.session_state.session_id[:8]}...")
        st.metric("Total Queries", st.session_state.total_queries)
        
        # Features showcase
        st.subheader("🎯 Enhanced AI Features")
        features = [
            "🔥 Gemini 2.0 Flash API",
            "🎯 Perfect Answer Selection",
            "🧠 Smart Query Analysis", 
            "🌐 Knowledge Graph (19,569 nodes)",
            "📚 RAG System (1,983 docs)",
            "🎭 6 Dynamic Personas",
            "📊 Confidence Scoring",
            "🔄 Multi-variant Generation"
        ]
        for feature in features:
            st.write(f"✅ {feature}")
        
        # Sample queries
        st.subheader("💡 Try These Queries")
        sample_queries = [
            "What vehicles are in our fleet?",
            "Show me maintenance records",
            "What are safety protocols?",
            "How to optimize fuel consumption?",
            "Tell me about route planning"
        ]
        
        for query in sample_queries:
            if st.button(query, key=f"sample_{query[:20]}"):
                st.session_state.user_input = query
        
        # Clear conversation
        if st.button("🗑️ Clear Conversation"):
            st.session_state.conversation_history = []
            st.session_state.session_id = str(uuid.uuid4())
            st.session_state.total_queries = 0
            st.rerun()
    
    # Main chat interface
    st.subheader("💬 Chat Interface")
    
    # Display conversation history
    for message in st.session_state.conversation_history:
        display_message(message["role"], message["content"], message.get("metadata"))
    
    # Chat input
    if prompt := st.chat_input("Type your fleet management question here..."):
        # Display user message
        display_message("user", prompt)
        st.session_state.conversation_history.append({
            "role": "user", 
            "content": prompt,
            "timestamp": datetime.now()
        })
        
        # Get AI response
        with st.spinner("🤖 AI is thinking..."):
            start_time = time.time()
            response_data = send_message(prompt, st.session_state.session_id)
            response_time = time.time() - start_time
        
        # Handle response
        if "error" in response_data:
            st.error(f"❌ Error: {response_data['error']}")
            if "detail" in response_data:
                st.write(response_data["detail"])
        else:
            # Display enhanced AI response
            ai_response = response_data.get("response", "No response received")
            metadata = {
                "confidence": response_data.get("confidence"),
                "persona": response_data.get("persona"),
                "response_time": response_time,
                "rag_sources": response_data.get("rag_sources", 0),
                "kg_relationships": response_data.get("kg_relationships", 0),
                "entities_found": response_data.get("entities_found", []),
                "processing_metadata": response_data.get("processing_metadata", {})
            }
            
            display_message("assistant", ai_response, metadata)
            st.session_state.conversation_history.append({
                "role": "assistant",
                "content": ai_response,
                "metadata": metadata,
                "timestamp": datetime.now()
            })
            
            # Update query count
            st.session_state.total_queries += 1
    
    # Footer
    st.markdown("---")
    st.markdown(
        "🚀 **Enhanced Motive Hackathon 2025 System** | "
        "🌐 **Backend API**: http://localhost:8000/docs | "
        "🔧 **Powered by**: Gemini 2.0 Flash, Knowledge Graph, RAG, Perfect Answer Selection"
    )

if __name__ == "__main__":
    main()
