# Fleet Management Chatbot Configuration

# API Configuration
API_HOST = "0.0.0.0"
API_PORT = 8000
DEBUG = True

# Model Configuration
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384

# Knowledge Graph Configuration
KG_MAX_DEPTH = 3
KG_MAX_NODES = 50

# RAG Configuration
RAG_TOP_K = 5
RAG_SIMILARITY_THRESHOLD = 0.7
RAG_HYBRID_WEIGHT = 0.6  # Weight for semantic vs keyword search

# Conversation Configuration
MAX_CONVERSATION_TURNS = 20
SESSION_TIMEOUT_HOURS = 24
MAX_SESSIONS_PER_USER = 10

# Confidence Scoring Weights
CONFIDENCE_WEIGHTS = {
    "rag_relevance": 0.3,
    "kg_coverage": 0.25,
    "llm_certainty": 0.3,
    "context_coherence": 0.15
}

# Persona Configuration
PERSONA_CONFIDENCE_THRESHOLD = 0.6

# LLM Configuration
LLM_MAX_TOKENS = 4000
LLM_TEMPERATURE = 0.7
LLM_TIMEOUT_SECONDS = 30

# Data Paths (relative to backend directory)
KNOWLEDGE_GRAPH_PATH = "../data/processed/fleet_knowledge_graph.json"
RAG_DATA_PATH = "../data/processed/web_content_processed.json"
EMBEDDINGS_CACHE_PATH = "../data/processed/embeddings_cache.json"

# Logging Configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
