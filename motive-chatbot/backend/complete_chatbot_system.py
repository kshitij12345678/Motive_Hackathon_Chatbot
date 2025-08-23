"""
Complete Multi-Turn Fleet Management Chatbot System
Integrates Knowledge Graph, RAG, LLM Pipeline with Advanced Features
"""

import os
import json
import uuid
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
import re

import boto3
import numpy as np
from sentence_transformers import SentenceTransformer
import networkx as nx
from rank_bm25 import BM25Okapi

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Conversation Memory Models
@dataclass
class ConversationTurn:
    """Represents a single turn in conversation"""
    id: str
    user_query: str
    bot_response: str
    timestamp: datetime
    persona: str
    confidence: float
    entities_mentioned: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)
    context_used: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ConversationSession:
    """Represents a complete conversation session"""
    session_id: str
    user_id: str
    turns: List[ConversationTurn] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    current_topic: Optional[str] = None
    persona_history: List[str] = field(default_factory=list)

class PersonaType(Enum):
    """Fleet management persona types"""
    FLEET_MANAGER = "fleet_manager"
    COMPLIANCE_OFFICER = "compliance_officer"
    DRIVER_SUPPORT = "driver_support"
    TECHNICAL_EXPERT = "technical_expert"
    SAFETY_ADVISOR = "safety_advisor"
    ANALYTICS_SPECIALIST = "analytics_specialist"

class QueryType(Enum):
    """Types of queries the system can handle"""
    SIMPLE = "simple"
    COMPLEX = "complex"
    FOLLOW_UP = "follow_up"
    CLARIFICATION = "clarification"
    MULTI_ENTITY = "multi_entity"

# Knowledge Graph and RAG Components
class FleetKnowledgeGraph:
    """Knowledge Graph for fleet management data"""
    
    def __init__(self, graph_path: str = None):
        self.graph = nx.Graph()
        if graph_path and os.path.exists(graph_path):
            self.load_graph(graph_path)
    
    def load_graph(self, graph_path: str):
        """Load knowledge graph from file"""
        if not graph_path or not os.path.exists(graph_path):
            logger.warning(f"Knowledge graph file not found: {graph_path}")
            return
            
        try:
            if graph_path.endswith('.gml'):
                self.graph = nx.read_gml(graph_path)
            elif graph_path.endswith('.json'):
                # Load JSON format knowledge graph
                with open(graph_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Convert JSON data to NetworkX graph
                self.graph = nx.Graph()
                
                # Handle the specific format: {"nodes": {...}, "relationships": [...]}
                nodes_data = data.get('nodes', {})
                relationships_data = data.get('relationships', [])
                
                # Add nodes from the nodes dictionary
                for node_id, node_attrs in nodes_data.items():
                    if isinstance(node_attrs, dict):
                        self.graph.add_node(node_id, **node_attrs)
                    else:
                        self.graph.add_node(node_id)
                
                # Add edges from relationships
                for rel in relationships_data:
                    if isinstance(rel, dict):
                        source = rel.get('from', rel.get('source', ''))
                        target = rel.get('to', rel.get('target', ''))
                        rel_type = rel.get('type', rel.get('relationship', 'related'))
                        confidence = rel.get('confidence', 0.5)
                        
                        if source and target:
                            self.graph.add_edge(source, target, 
                                              relationship=rel_type, 
                                              confidence=confidence)
                
                # Alternative format - direct edges list
                for edge_data in data.get('edges', []):
                    if isinstance(edge_data, list) and len(edge_data) >= 2:
                        # Format: [source, target, {attributes}]
                        source = edge_data[0]
                        target = edge_data[1]
                        edge_attrs = edge_data[2] if len(edge_data) > 2 and isinstance(edge_data[2], dict) else {}
                        
                        if source and target:
                            # Add nodes if they don't exist (NetworkX will auto-create them)
                            if source not in self.graph:
                                self.graph.add_node(source)
                            if target not in self.graph:
                                self.graph.add_node(target)
                            self.graph.add_edge(source, target, **edge_attrs)
                    elif isinstance(edge_data, dict):
                        source = edge_data.get('source', edge_data.get('from', ''))
                        target = edge_data.get('target', edge_data.get('to', ''))
                        if source and target:
                            # Add nodes if they don't exist
                            if source not in self.graph:
                                self.graph.add_node(source)
                            if target not in self.graph:
                                self.graph.add_node(target)
                            self.graph.add_edge(source, target, **edge_data)
            
            logger.info(f"Loaded knowledge graph with {self.graph.number_of_nodes()} nodes and {self.graph.number_of_edges()} edges")
        except Exception as e:
            logger.error(f"Error loading knowledge graph: {e}")
            import traceback
            traceback.print_exc()
            self.graph = nx.Graph()  # Empty graph as fallback
    
    def find_related_entities(self, entity: str, max_hops: int = 2) -> List[Tuple[str, str, float]]:
        """Find entities related to given entity within max_hops"""
        if entity not in self.graph:
            return []
        
        related = []
        visited = set()
        queue = [(entity, 0)]
        
        while queue:
            current_entity, hop = queue.pop(0)
            if current_entity in visited or hop >= max_hops:
                continue
            
            visited.add(current_entity)
            
            for neighbor in self.graph.neighbors(current_entity):
                if neighbor not in visited:
                    edge_data = self.graph.get_edge_data(current_entity, neighbor)
                    relationship = edge_data.get('relationship', 'related')
                    confidence = edge_data.get('confidence', 0.5)
                    
                    related.append((neighbor, relationship, confidence))
                    queue.append((neighbor, hop + 1))
        
        return related[:20]  # Limit results
    
    def get_entity_context(self, entities: List[str]) -> Dict[str, Any]:
        """Get context for multiple entities"""
        context = {
            'entities': entities,
            'relationships': [],
            'connected_entities': set()
        }
        
        for entity in entities:
            related = self.find_related_entities(entity)
            context['relationships'].extend([
                {'from': entity, 'to': rel[0], 'type': rel[1], 'confidence': rel[2]}
                for rel in related
            ])
            context['connected_entities'].update([rel[0] for rel in related])
        
        return context

class FleetRAGSystem:
    """RAG system for fleet management documents"""
    
    def __init__(self, processed_data_path: str):
        self.documents = []
        self.embeddings = None
        self.bm25 = None
        self.encoder = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Load processed data
        self.load_data(processed_data_path)
        self.build_indices()
    
    def load_data(self, data_path: str):
        """Load processed documents"""
        if not data_path or not os.path.exists(data_path):
            logger.warning(f"RAG data file not found: {data_path}")
            self.documents = []
            return
            
        try:
            with open(data_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle different data formats
            if 'documents' in data:
                # Format: {"documents": [...]}
                self.documents = data['documents']
            elif 'pages' in data:
                # Format: {"pages": {...}}
                pages = data['pages']
                self.documents = []
                for page_id, page_data in pages.items():
                    if isinstance(page_data, dict) and 'content' in page_data:
                        doc = {
                            'content': page_data['content'],
                            'metadata': {
                                'page_id': page_id,
                                'word_count': page_data.get('word_count', 0),
                                'tags': page_data.get('tags', [])
                            }
                        }
                        self.documents.append(doc)
            else:
                # Fallback: assume it's a list
                if isinstance(data, list):
                    self.documents = data
                else:
                    self.documents = []
                    
            logger.info(f"Loaded {len(self.documents)} documents for RAG")
        except Exception as e:
            logger.error(f"Error loading RAG data: {e}")
            import traceback
            traceback.print_exc()
            self.documents = []
    
    def build_indices(self):
        """Build search indices"""
        if not self.documents:
            logger.warning("No documents to build indices for")
            return
        
        logger.info(f"Building indices for {len(self.documents)} documents...")
        
        # Build embeddings in batches to avoid memory issues
        texts = [doc['content'] for doc in self.documents]
        
        # Limit document length to avoid very long texts
        max_length = 1000  # Limit to 1000 characters per document
        texts = [text[:max_length] if len(text) > max_length else text for text in texts]
        
        # Process in smaller batches
        batch_size = 100
        embeddings_list = []
        
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i+batch_size]
            logger.info(f"Processing embedding batch {i//batch_size + 1}/{(len(texts) + batch_size - 1)//batch_size}")
            
            try:
                batch_embeddings = self.encoder.encode(batch_texts, batch_size=32, show_progress_bar=False)
                embeddings_list.append(batch_embeddings)
            except Exception as e:
                logger.error(f"Error processing batch {i//batch_size + 1}: {e}")
                # Create zero embeddings as fallback
                import numpy as np
                batch_embeddings = np.zeros((len(batch_texts), 384))  # MiniLM dimension
                embeddings_list.append(batch_embeddings)
        
        if embeddings_list:
            import numpy as np
            self.embeddings = np.vstack(embeddings_list)
        else:
            self.embeddings = None
        
        # Build BM25 index
        tokenized_docs = [doc['content'][:max_length].lower().split() for doc in self.documents]
        self.bm25 = BM25Okapi(tokenized_docs)
        
        logger.info("Built RAG indices successfully")
    
    def semantic_search(self, query: str, top_k: int = 5) -> List[Dict]:
        """Semantic search using embeddings"""
        if self.embeddings is None:
            return []
        
        query_embedding = self.encoder.encode([query])
        similarities = np.dot(self.embeddings, query_embedding.T).flatten()
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            results.append({
                'content': self.documents[idx]['content'],
                'metadata': self.documents[idx].get('metadata', {}),
                'score': float(similarities[idx])
            })
        
        return results
    
    def keyword_search(self, query: str, top_k: int = 5) -> List[Dict]:
        """Keyword search using BM25"""
        if self.bm25 is None:
            return []
        
        tokenized_query = query.lower().split()
        scores = self.bm25.get_scores(tokenized_query)
        top_indices = np.argsort(scores)[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            if scores[idx] > 0:
                results.append({
                    'content': self.documents[idx]['content'],
                    'metadata': self.documents[idx].get('metadata', {}),
                    'score': float(scores[idx])
                })
        
        return results
    
    def hybrid_search(self, query: str, top_k: int = 10) -> List[Dict]:
        """Hybrid search combining semantic and keyword search"""
        semantic_results = self.semantic_search(query, top_k)
        keyword_results = self.keyword_search(query, top_k)
        
        # Combine and deduplicate
        all_results = {}
        
        for result in semantic_results:
            content_hash = hash(result['content'])
            if content_hash not in all_results:
                result['search_type'] = 'semantic'
                all_results[content_hash] = result
        
        for result in keyword_results:
            content_hash = hash(result['content'])
            if content_hash not in all_results:
                result['search_type'] = 'keyword'
                all_results[content_hash] = result
            else:
                # Boost score if found in both
                all_results[content_hash]['score'] = (all_results[content_hash]['score'] + result['score']) / 2
                all_results[content_hash]['search_type'] = 'hybrid'
        
        # Sort by score and return top results
        results = list(all_results.values())
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:top_k]

class LLMService:
    """Service for interacting with AWS Bedrock LLMs"""
    
    def __init__(self):
        self.bedrock = boto3.client(
            'bedrock-runtime',
            region_name=os.getenv('AWS_REGION', 'us-east-1'),
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
        )
        self.claude_model = os.getenv('CLAUDE_MODEL_ID', 'us.anthropic.claude-3-5-sonnet-20241022-v2:0')
        self.nova_model = os.getenv('NOVA_MODEL_ID', 'us.amazon.nova-pro-v1:0')
    
    async def analyze_query_and_persona(self, query: str, conversation_history: List[Dict] = None) -> Dict[str, Any]:
        """PROMPT 1: Combined persona detection and query decomposition"""
        
        history_context = ""
        if conversation_history:
            recent_history = conversation_history[-2:]  # Last 2 turns
            history_context = "\n".join([
                f"User: {turn['user_query']}\nBot: {turn['bot_response'][:100]}..."
                for turn in recent_history
            ])
        
        prompt = f"""
Fleet Management Query Analysis - Be precise and focused:

Query: "{query}"
History: {history_context}

Analyze and return JSON with:
{{
  "persona": "fleet_manager|compliance_officer|driver_support|technical_expert|safety_advisor|analytics_specialist",
  "intent": "greeting|vehicle_inquiry|driver_management|maintenance|safety|fuel|route|compliance|general",
  "entities": ["specific fleet entities if mentioned"],
  "sub_queries": ["break into focused parts if complex"],
  "complexity": 1-10,
  "response_type": "explanation|data|recommendation|troubleshooting",
  "needs_data": true/false
}}

Guidelines:
- For greetings/social: needs_data=false, intent="greeting"
- For fleet questions: needs_data=true, extract specific entities
- Keep entities specific and relevant
- Sub-queries should be focused, not verbose

Return only valid JSON.
"""
        
        try:
            response = self.bedrock.invoke_model(
                modelId=self.claude_model,
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 800,
                    "messages": [{"role": "user", "content": prompt}]
                })
            )
            
            result = json.loads(response['body'].read())
            content = result['content'][0]['text']
            
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                return {
                    "persona": "fleet_manager",
                    "intent": "general_inquiry",
                    "entities": [],
                    "sub_queries": [query],
                    "complexity": 5,
                    "response_type": "explanation"
                }
                
        except Exception as e:
            logger.error(f"Error in query analysis: {e}")
            return {
                "persona": "fleet_manager",
                "intent": "general_inquiry", 
                "entities": [],
                "sub_queries": [query],
                "complexity": 5,
                "response_type": "explanation"
            }
    
    async def generate_response_variants(self, query: str, rag_results: List[Dict], kg_context: Dict, persona: str, sub_queries: List[str]) -> List[Dict[str, Any]]:
        """PROMPT 2: Generate 3-4 response variants using RAG + KG data"""
        
        # Prepare context efficiently
        rag_content = "\n".join([f"Doc {i+1}: {doc['content'][:300]}" for i, doc in enumerate(rag_results[:5])])
        kg_entities = ", ".join(kg_context.get('entities', []))
        kg_relationships = kg_context.get('relationships', [])[:8]  # Top 8 relationships
        
        prompt = f"""
Fleet Management Response Generation - Create humanized, helpful responses:

QUERY: {query}
SUB-QUERIES: {', '.join(sub_queries)}
PERSONA: {persona}

RAG DOCUMENTS:
{rag_content}

KNOWLEDGE GRAPH:
Entities: {kg_entities}
Relationships: {json.dumps(kg_relationships, indent=1)}

Generate 3 response variants as JSON array:
[
  {{"variant": 1, "response": "direct helpful answer", "focus": "primary"}},
  {{"variant": 2, "response": "alternative perspective", "focus": "secondary"}},
  {{"variant": 3, "response": "detailed explanation", "focus": "comprehensive"}}
]

Response Guidelines:
- Answer exactly what user asks - no more, no less
- Be conversational and polite, not robotic
- Use RAG data naturally, don't force it
- Keep responses 1-3 sentences unless more detail needed
- Match {persona} tone but stay human
- If greeting, respond warmly without fleet data

Return only JSON array.
"""
        
        try:
            response = self.bedrock.invoke_model(
                modelId=self.claude_model,
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 1500,
                    "messages": [{"role": "user", "content": prompt}]
                })
            )
            
            result = json.loads(response['body'].read())
            content = result['content'][0]['text']
            
            # Extract JSON array
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                variants = json.loads(json_match.group())
                return [{'model': 'claude', 'response': v['response'], 'confidence': 0.85, 'focus': v.get('focus', 'general')} for v in variants]
            else:
                # Fallback single response
                return [{
                    'model': 'claude',
                    'response': f"Based on our fleet data and {persona} perspective, I can help you with {query}. Let me provide specific information from our systems.",
                    'confidence': 0.7,
                    'focus': 'general'
                }]
                
        except Exception as e:
            logger.error(f"Error generating variants: {e}")
            return [{
                'model': 'fallback',
                'response': f"I can assist with your fleet management query from a {persona} perspective. Please provide more details for specific guidance.",
                'confidence': 0.5,
                'focus': 'general'
            }]
    
    async def curate_final_response(self, query: str, response_variants: List[Dict], persona: str, conversation_history: List[Dict]) -> Dict[str, Any]:
        """PROMPT 3: Select and curate the final response"""
        
        variants_text = "\n".join([
            f"Option {i+1} ({v.get('focus', 'general')}): {v['response']}"
            for i, v in enumerate(response_variants)
        ])
        
        recent_context = ""
        if conversation_history:
            recent_context = f"Previous: {conversation_history[-1]['user_query']} -> {conversation_history[-1]['bot_response'][:100]}..."
        
        prompt = f"""
Fleet Management Response Curation:

ORIGINAL QUERY: {query}
PERSONA: {persona}
CONTEXT: {recent_context}

RESPONSE OPTIONS:
{variants_text}

Select the best response and enhance it. Return JSON:
{{
  "selected_option": 1-4,
  "final_response": "enhanced and curated response",
  "confidence": 0.1-1.0,
  "reasoning": "why this option was selected"
}}

Choose based on:
- Best answers the query
- Matches {persona} expertise
- Uses fleet data effectively
- Professional and actionable
- Maintains conversation flow

Return only JSON.
"""
        
        try:
            response = self.bedrock.invoke_model(
                modelId=self.claude_model,
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 1000,
                    "messages": [{"role": "user", "content": prompt}]
                })
            )
            
            result = json.loads(response['body'].read())
            content = result['content'][0]['text']
            
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                curation_result = json.loads(json_match.group())
                return {
                    'response': curation_result.get('final_response', response_variants[0]['response']),
                    'confidence': curation_result.get('confidence', 0.8),
                    'model': 'curated',
                    'selected_option': curation_result.get('selected_option', 1),
                    'reasoning': curation_result.get('reasoning', 'Selected best option')
                }
            else:
                # Fallback: select highest confidence variant
                best_variant = max(response_variants, key=lambda x: x.get('confidence', 0))
                return {
                    'response': best_variant['response'],
                    'confidence': best_variant.get('confidence', 0.7),
                    'model': 'fallback',
                    'selected_option': 1,
                    'reasoning': 'Fallback selection'
                }
                
        except Exception as e:
            logger.error(f"Error in curation: {e}")
            best_variant = max(response_variants, key=lambda x: x.get('confidence', 0)) if response_variants else {
                'response': 'I can help with fleet management. Please provide more details.',
                'confidence': 0.5
            }
            return {
                'response': best_variant['response'],
                'confidence': 0.6,
                'model': 'error_fallback',
                'selected_option': 1,
                'reasoning': 'Error fallback'
            }

class PersonaDetector:
    """Detects appropriate persona based on query content"""
    
    def __init__(self):
        self.persona_keywords = {
            PersonaType.FLEET_MANAGER: [
                'cost', 'budget', 'efficiency', 'resource', 'optimization', 'planning', 
                'allocation', 'performance', 'ROI', 'utilization', 'operations'
            ],
            PersonaType.COMPLIANCE_OFFICER: [
                'regulation', 'compliance', 'audit', 'legal', 'requirement', 'standard',
                'policy', 'violation', 'documentation', 'certification', 'inspection'
            ],
            PersonaType.DRIVER_SUPPORT: [
                'driver', 'training', 'support', 'help', 'assistance', 'guidance',
                'instructions', 'issue', 'problem', 'question', 'how to'
            ],
            PersonaType.TECHNICAL_EXPERT: [
                'technical', 'system', 'integration', 'API', 'configuration', 'setup',
                'troubleshoot', 'error', 'bug', 'feature', 'functionality'
            ],
            PersonaType.SAFETY_ADVISOR: [
                'safety', 'risk', 'accident', 'incident', 'hazard', 'prevention',
                'protection', 'secure', 'danger', 'precaution', 'warning'
            ],
            PersonaType.ANALYTICS_SPECIALIST: [
                'data', 'analytics', 'report', 'metrics', 'analysis', 'statistics',
                'dashboard', 'insight', 'trend', 'pattern', 'visualization'
            ]
        }
    
    def detect_persona(self, query: str, conversation_history: List[ConversationTurn] = None) -> Tuple[PersonaType, float]:
        """Detect most appropriate persona for the query"""
        
        query_lower = query.lower()
        scores = {}
        
        # Score based on keyword matching
        for persona, keywords in self.persona_keywords.items():
            score = sum(1 for keyword in keywords if keyword in query_lower)
            scores[persona] = score
        
        # Consider conversation history for context
        if conversation_history:
            recent_personas = [turn.persona for turn in conversation_history[-3:]]
            for persona_str in recent_personas:
                try:
                    persona = PersonaType(persona_str)
                    scores[persona] = scores.get(persona, 0) + 0.5
                except ValueError:
                    continue
        
        # Select best persona
        if not scores or max(scores.values()) == 0:
            return PersonaType.FLEET_MANAGER, 0.5  # Default
        
        best_persona = max(scores, key=scores.get)
        confidence = min(scores[best_persona] / 3.0, 1.0)  # Normalize to 0-1
        
        return best_persona, confidence

class ConversationMemory:
    """Manages conversation history and context"""
    
    def __init__(self):
        self.sessions: Dict[str, ConversationSession] = {}
        self.session_timeout = timedelta(hours=1)
    
    def get_or_create_session(self, session_id: str, user_id: str = "default") -> ConversationSession:
        """Get existing session or create new one"""
        if session_id not in self.sessions:
            self.sessions[session_id] = ConversationSession(
                session_id=session_id,
                user_id=user_id
            )
        
        session = self.sessions[session_id]
        session.last_activity = datetime.now()
        return session
    
    def add_turn(self, session_id: str, user_query: str, bot_response: str, 
                 persona: PersonaType, confidence: float, context: Dict[str, Any]):
        """Add a conversation turn"""
        session = self.get_or_create_session(session_id)
        
        turn = ConversationTurn(
            id=str(uuid.uuid4()),
            user_query=user_query,
            bot_response=bot_response,
            timestamp=datetime.now(),
            persona=persona.value,
            confidence=confidence,
            context_used=context
        )
        
        session.turns.append(turn)
        session.persona_history.append(persona.value)
        
        # Keep last 20 turns
        if len(session.turns) > 20:
            session.turns = session.turns[-20:]
    
    def get_conversation_history(self, session_id: str, last_n: int = 5) -> List[Dict]:
        """Get recent conversation history"""
        if session_id not in self.sessions:
            return []
        
        session = self.sessions[session_id]
        recent_turns = session.turns[-last_n:] if session.turns else []
        
        return [
            {
                'user_query': turn.user_query,
                'bot_response': turn.bot_response,
                'timestamp': turn.timestamp.isoformat(),
                'persona': turn.persona,
                'confidence': turn.confidence
            }
            for turn in recent_turns
        ]
    
    def cleanup_expired_sessions(self):
        """Remove expired sessions"""
        now = datetime.now()
        expired = [
            session_id for session_id, session in self.sessions.items()
            if now - session.last_activity > self.session_timeout
        ]
        
        for session_id in expired:
            del self.sessions[session_id]
        
        if expired:
            logger.info(f"Cleaned up {len(expired)} expired sessions")

class ConfidenceScorer:
    """Scores confidence in responses"""
    
    @staticmethod
    def calculate_confidence(context: Dict[str, Any], query_decomposition: Dict, response: Dict) -> float:
        """Calculate overall confidence score"""
        
        scores = []
        
        # RAG context quality
        rag_results = context.get('rag_results', [])
        if rag_results:
            avg_rag_score = np.mean([r['score'] for r in rag_results])
            scores.append(min(avg_rag_score, 1.0))
        
        # Knowledge graph context
        kg_context = context.get('kg_context', {})
        if kg_context.get('relationships'):
            kg_score = min(len(kg_context['relationships']) / 10.0, 1.0)
            scores.append(kg_score)
        
        # Query complexity vs context match
        complexity = query_decomposition.get('complexity_score', 5)
        context_richness = (len(rag_results) + len(kg_context.get('relationships', []))) / 20.0
        complexity_match = max(0, 1 - abs(complexity/10 - context_richness))
        scores.append(complexity_match)
        
        # Model confidence
        model_confidence = response.get('confidence', 0.5)
        scores.append(model_confidence)
        
        # Calculate weighted average
        if scores:
            return np.mean(scores)
        else:
            return 0.5

class CompleteFleetChatbot:
    """Complete multi-turn fleet chatbot system"""
    
    def __init__(self, kg_path: str, rag_data_path: str, test_mode: bool = False):
        # Initialize components
        self.knowledge_graph = FleetKnowledgeGraph(kg_path)
        self.rag_system = FleetRAGSystem(rag_data_path)
        self.llm_service = LLMService() if not test_mode else None
        self.persona_detector = PersonaDetector()
        self.conversation_memory = ConversationMemory()
        self.confidence_scorer = ConfidenceScorer()
        self.test_mode = test_mode
        
        logger.info("Complete Fleet Chatbot initialized successfully")
    
    async def process_query(self, query: str, session_id: str = None, user_id: str = "default") -> Dict[str, Any]:
        """Simplified 4-step pipeline: Query Analysis → RAG/KG → LLM Generation → Response Selection"""
        
        # Generate session ID if not provided
        if session_id is None:
            session_id = str(uuid.uuid4())
        
        try:
            print(f"\n🔍 STEP 1: QUERY ANALYSIS")
            print(f"Original Query: '{query}'")
            
            # 1. Get conversation context
            conversation_history = self.conversation_memory.get_conversation_history(session_id)
            
            # STEP 1: Query Analysis + Persona Detection
            if self.test_mode:
                query_lower = query.lower()
                
                # Debug: Step-by-step analysis
                print(f"🔧 DEBUG: Analyzing query: '{query_lower}'")
                detected_intent = self._determine_intent(query_lower)
                needs_data = self._needs_data_lookup(query_lower)
                print(f"🔧 DEBUG: Intent detected: {detected_intent}")
                print(f"🔧 DEBUG: Needs data: {needs_data}")
                
                analysis = {
                    "persona": self._detect_test_persona(query_lower),
                    "intent": detected_intent,
                    "entities": self._extract_test_entities(query_lower) if needs_data else [],
                    "sub_queries": [query],
                    "complexity": len(query.split()),
                    "response_type": "explanation",
                    "needs_data": needs_data
                }
            else:
                analysis = await self.llm_service.analyze_query_and_persona(query, conversation_history)
                analysis["needs_data"] = analysis.get("intent", "general") not in ["greeting", "goodbye", "thanks"]
            
            print(f"📊 Analysis Result:")
            print(f"  - Persona: {analysis['persona']}")  
            print(f"  - Intent: {analysis['intent']}")
            print(f"  - Needs Data: {analysis['needs_data']}")
            print(f"  - Entities: {analysis['entities']}")
            print(f"  - Sub-queries: {analysis['sub_queries']}")
            
            # Convert persona string to PersonaType for compatibility
            persona_str = analysis.get('persona', 'fleet_manager')
            try:
                persona = PersonaType(persona_str)
            except ValueError:
                persona = PersonaType.FLEET_MANAGER
            
            print(f"\n🔍 STEP 2: RAG/KG RETRIEVAL")
            
            # STEP 2: RAG + Knowledge Graph (only if data is needed)
            rag_results = []
            kg_context = {'entities': [], 'relationships': []}
            manual_entities = []
            
            if analysis.get('needs_data', True):
                print(f"🔎 Data lookup required - performing RAG and KG search...")
                
                # RAG retrieval
                rag_results = self.rag_system.hybrid_search(query, top_k=8)
                print(f"📚 RAG Results: {len(rag_results)} documents found")
                
                # Knowledge graph reasoning  
                entities = analysis.get('entities', [])
                kg_context = self.knowledge_graph.get_entity_context(entities)
                
                # Enhanced entity search from query words
                query_words = query.lower().split()
                for word in query_words:
                    matching_entities = [entity for entity in self.knowledge_graph.graph.nodes() 
                                       if word in entity.lower()]
                    manual_entities.extend(matching_entities[:2])
                
                print(f"🌐 KG Results: {len(kg_context.get('relationships', []))} relationships found")
                print(f"🎯 Manual Entities: {manual_entities[:5]}")
                
                # Multi-hop reasoning for complex queries
                if analysis.get('complexity', 5) > 7:
                    print(f"🔀 Complex query detected - expanding entity search...")
                    expanded_entities = set(entities)
                    for entity in entities:
                        related = self.knowledge_graph.find_related_entities(entity, max_hops=2)
                        expanded_entities.update([rel[0] for rel in related[:5]])
                    kg_context = self.knowledge_graph.get_entity_context(list(expanded_entities))
            else:
                print(f"💬 Simple greeting/social query - skipping data lookup")
            
            print(f"\n🤖 STEP 3: LLM RESPONSE GENERATION")
            
            # STEP 3: Generate multiple response variants
            if self.test_mode:
                print(f"🧪 Test mode - generating response variants...")
                print(f"🔧 DEBUG: Passing to response generation:")
                print(f"  - Query: '{query}'")
                print(f"  - Intent: {analysis.get('intent', 'unknown')}")
                print(f"  - Needs Data: {analysis.get('needs_data', True)}")
                print(f"  - RAG Results: {len(rag_results)}")
                print(f"  - Manual Entities: {len(manual_entities)}")
                
                response_variants = [{
                    'model': 'test',
                    'response': self._generate_test_response(query, {
                        'rag_results': rag_results,
                        'kg_context': kg_context,
                        'manual_entities': manual_entities,
                        'needs_data': analysis.get('needs_data', True)
                    }, persona, analysis.get('intent', 'general')),
                    'confidence': 0.8,
                    'focus': 'general'
                }]
            else:
                print(f"🔗 Real LLM mode - generating response variants...")
                response_variants = await self.llm_service.generate_response_variants(
                    query, rag_results, kg_context, persona_str, analysis.get('sub_queries', [query])
                )
            
            print(f"📝 Generated {len(response_variants)} response variants")
            
            print(f"\n🎯 STEP 4: RESPONSE SELECTION")
            
            # STEP 4: Select best response
            if self.test_mode:
                best_response = response_variants[0] if response_variants else {
                    'response': 'Hello! How can I help you with fleet management today?',
                    'confidence': 0.7,
                    'model': 'test'
                }
                print(f"✅ Selected test response (confidence: {best_response.get('confidence', 0.7)})")
            else:
                print(f"🧠 LLM selecting best response from variants...")
                best_response = await self.llm_service.curate_final_response(
                    query, response_variants, persona_str, conversation_history
                )
                print(f"✅ Selected response option {best_response.get('selected_option', 1)}")
            
            print(f"💬 Final Response: {best_response['response'][:100]}...")
            
            # Calculate confidence and store conversation
            combined_context = {
                'rag_results': rag_results,
                'kg_context': kg_context,
                'conversation_history': conversation_history,
                'persona': persona.value,
                'analysis': analysis,
                'manual_entities': manual_entities
            }
            
            overall_confidence = self.confidence_scorer.calculate_confidence(
                combined_context, analysis, best_response
            )
            
            # 9. Store conversation turn
            self.conversation_memory.add_turn(
                session_id, query, best_response['response'], 
                persona, overall_confidence, combined_context
            )
            
            # 10. Prepare response
            entities_found = analysis.get('entities', [])  # Fix: get entities from analysis
            response = {
                'session_id': session_id,
                'response': best_response['response'],
                'confidence': overall_confidence,
                'persona': persona.value,
                'query_type': analysis.get('intent', 'general'),
                'entities_found': entities_found,
                'rag_sources': len(rag_results),
                'kg_relationships': len(kg_context.get('relationships', [])),
                'conversation_turns': len(conversation_history) + 1,
                'processing_metadata': {
                    'model_used': best_response.get('model', 'unknown'),
                    'complexity_score': analysis.get('complexity', 5),
                    'response_variants': len(response_variants),
                    'selected_option': best_response.get('selected_option', 1),
                    'timestamp': datetime.now().isoformat()
                }
            }
            
            return response
            
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return {
                'session_id': session_id,
                'response': "I apologize, but I encountered an error processing your request. Please try again.",
                'confidence': 0.1,
                'persona': PersonaType.FLEET_MANAGER.value,
                'error': str(e)
            }
    
    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get summary of conversation session"""
        if session_id not in self.conversation_memory.sessions:
            return {'error': 'Session not found'}
        
        session = self.conversation_memory.sessions[session_id]
        
        return {
            'session_id': session_id,
            'user_id': session.user_id,
            'total_turns': len(session.turns),
            'created_at': session.created_at.isoformat(),
            'last_activity': session.last_activity.isoformat(),
            'personas_used': list(set(session.persona_history)),
            'avg_confidence': np.mean([turn.confidence for turn in session.turns]) if session.turns else 0,
            'conversation_history': self.conversation_memory.get_conversation_history(session_id, last_n=10)
        }
    
    def _generate_test_response(self, query: str, context: dict, persona, intent: str) -> str:
        """Generate humanized, contextual responses based on query intent"""
        
        needs_data = context.get('needs_data', True)
        rag_docs = context.get('rag_results', [])
        kg_context = context.get('kg_context', {})
        manual_entities = context.get('manual_entities', [])
        
        print(f"🔧 DEBUG: Response generation context:")
        print(f"  - Intent: {intent}")
        print(f"  - Needs Data: {needs_data}")
        print(f"  - RAG Docs: {len(rag_docs)}")
        print(f"  - Manual Entities: {len(manual_entities)}")
        
        # Handle different intents appropriately
        if intent in ['greeting', 'hello']:
            return f"Hello! I'm your fleet management assistant. How can I help you today?"
        
        elif intent in ['goodbye', 'bye']:
            return f"Goodbye! Feel free to reach out if you need any fleet management assistance."
        
        elif intent in ['thanks', 'thank_you']:
            return f"You're welcome! I'm here to help with any fleet management questions you might have."
        
        # For data-requiring queries, use RAG and KG information
        elif needs_data and (rag_docs or manual_entities):
            print(f"🔧 Building data-driven response with available data...")
            # Build response with actual data
            persona_intro = {
                'fleet_manager': "Based on our fleet data, ",
                'technical_expert': "From a technical perspective, ",
                'safety_advisor': "Regarding safety and compliance, ",
                'compliance_officer': "For regulatory compliance, ",
                'driver_support': "To assist with driver operations, ",
                'analytics_specialist': "Looking at our analytics, "
            }.get(persona.value if hasattr(persona, 'value') else str(persona), "")
            
            # Extract relevant information from RAG
            relevant_info = []
            if rag_docs:
                print(f"🔧 Processing {len(rag_docs)} RAG documents...")
                for doc in rag_docs[:2]:  # Top 2 most relevant
                    content = doc.get('content', '')
                    if content and len(content) > 50:
                        # Extract first meaningful sentence
                        sentences = [s.strip() for s in content.split('.') if len(s.strip()) > 20]
                        if sentences:
                            clean_sentence = sentences[0].replace('METADATA:', '').replace('CONTENT:', '').strip()
                            if clean_sentence and 'Lorem ipsum' not in clean_sentence:
                                relevant_info.append(clean_sentence)
                                print(f"🔧 Added relevant info: {clean_sentence[:50]}...")
            
            # Build response
            if relevant_info:
                response = f"{persona_intro}{relevant_info[0]}."
                if len(relevant_info) > 1:
                    response += f" Additionally, {relevant_info[1].lower()}."
                response += " Would you like more specific information?"
                print(f"🔧 Built response with RAG data: {response[:50]}...")
                return response
            
            # Fallback with entities if no good RAG content
            elif manual_entities:
                print(f"🔧 Using manual entities fallback...")
                fleet_entities = [e for e in manual_entities[:3] if 'vehicle' in e.lower() or 'fleet' in e.lower()]
                if fleet_entities:
                    return f"{persona_intro}I can help you with information about {', '.join(fleet_entities)} and other fleet operations. What specific details would you like to know?"
        
        # For data-requiring queries but no data available, still provide fleet-specific response
        elif needs_data:
            print(f"🔧 Data needed but none available - providing fleet-specific response...")
            intent_responses = {
                'vehicle_inquiry': "I can help you with vehicle information from our fleet. Let me access the most current data for you.",
                'driver_management': "I can assist with driver-related queries including schedules, performance, and compliance.",
                'safety_compliance': "I can provide information about safety protocols and compliance requirements for our fleet operations.",
                'maintenance_inquiry': "I can help with maintenance schedules, service records, and preventive maintenance planning.",
                'fuel_management': "I can provide fuel efficiency data, consumption reports, and cost analysis for our fleet.",
                'route_planning': "I can assist with route optimization, delivery schedules, and navigation planning.",
                'general_inquiry': "I can help you with various fleet management operations and data analysis."
            }
            return intent_responses.get(intent, "I can assist you with fleet management operations. What specific information are you looking for?")
        
        print(f"🔧 Using generic fallback response...")
        # Generic helpful response for other cases
        return f"I can assist you with fleet management operations. What specific information are you looking for?"
    
    def _needs_data_lookup(self, query_lower: str) -> bool:
        """Determine if query needs RAG/KG data lookup"""
        # Simple greetings and social responses don't need data
        query_words = query_lower.split()
        social_words = ['hello', 'hi', 'hey', 'goodbye', 'bye', 'thanks', 'thank', 'please', 'sorry']
        
        print(f"🔧 DEBUG: Data lookup check for: '{query_lower}'")
        print(f"🔧 DEBUG: Query words: {query_words}")
        print(f"🔧 DEBUG: Social words check: {[word for word in query_words if word in social_words]}")
        
        # If query is just social interaction, no data needed
        if len(query_words) <= 3 and any(word in social_words for word in query_words):
            print(f"🔧 DEBUG: Short social query detected - no data needed")
            return False
        
        # Questions about fleet operations need data
        fleet_keywords = [
            'vehicle', 'truck', 'car', 'driver', 'route', 'maintenance', 'fuel', 
            'safety', 'compliance', 'tracking', 'fleet', 'management', 'data',
            'report', 'analytics', 'cost', 'efficiency', 'performance', 'what', 'how', 'when', 'where'
        ]
        
        found_keywords = [keyword for keyword in fleet_keywords if keyword in query_lower]
        print(f"🔧 DEBUG: Fleet keywords found: {found_keywords}")
        
        result = any(keyword in query_lower for keyword in fleet_keywords)
        print(f"🔧 DEBUG: Needs data result: {result}")
        return result
    
    def _detect_test_persona(self, query_lower: str) -> str:
        """Detect persona for test mode"""
        if any(word in query_lower for word in ['safety', 'compliance', 'regulation']):
            return 'safety_advisor'
        elif any(word in query_lower for word in ['driver', 'support', 'help']):
            return 'driver_support'
        elif any(word in query_lower for word in ['technical', 'system', 'API']):
            return 'technical_expert'
        elif any(word in query_lower for word in ['data', 'analytics', 'report']):
            return 'analytics_specialist'
        elif any(word in query_lower for word in ['audit', 'legal', 'policy']):
            return 'compliance_officer'
        else:
            return 'fleet_manager'
    
    def _extract_test_entities(self, query_lower: str) -> List[str]:
        """Extract entities for test mode"""
        entities = []
        if any(word in query_lower for word in ['vehicle', 'truck', 'car', 'van']):
            entities.extend(['VEHICLE_001', 'VEHICLE_002', 'VEHICLE_003'])
        if any(word in query_lower for word in ['driver', 'operator']):
            entities.extend(['DRIVER_001', 'DRIVER_002'])
        if any(word in query_lower for word in ['route', 'path']):
            entities.extend(['ROUTE_001', 'ROUTE_002'])
        if any(word in query_lower for word in ['maintenance', 'repair']):
            entities.extend(['MAINTENANCE_001', 'MAINTENANCE_002'])
        if any(word in query_lower for word in ['fuel', 'gas']):
            entities.extend(['FUEL_001', 'FUEL_002'])
        
        # If no specific entities found, add some general fleet entities
        if not entities:
            entities = ['VEHICLE_001', 'DRIVER_001', 'ROUTE_001']
        
        return entities
    
    def _determine_intent(self, query_lower: str) -> str:
        """Determine query intent for test mode"""
        # Check for social/greeting patterns first (exact word matches)
        query_words = query_lower.split()
        print(f"🔧 DEBUG: Intent detection for: '{query_lower}'")
        print(f"🔧 DEBUG: Query words: {query_words}")
        
        if any(word in ['hello', 'hi', 'hey'] for word in query_words):
            print(f"🔧 DEBUG: Detected greeting")
            return 'greeting'
        elif any(word in ['goodbye', 'bye'] for word in query_words):
            print(f"🔧 DEBUG: Detected goodbye")
            return 'goodbye'  
        elif any(word in ['thanks', 'thank', 'thankyou'] for word in query_words):
            print(f"🔧 DEBUG: Detected thanks")
            return 'thanks'
        
        # Fleet-specific intents (substring matches for compound words)
        elif any(word in query_lower for word in ['vehicle', 'truck', 'car', 'van', 'fleet']):
            print(f"🔧 DEBUG: Detected vehicle_inquiry")
            return 'vehicle_inquiry'
        elif any(word in query_lower for word in ['driver', 'operator']):
            print(f"🔧 DEBUG: Detected driver_management")
            return 'driver_management'
        elif any(word in query_lower for word in ['safety', 'compliance']):
            print(f"🔧 DEBUG: Detected safety_compliance")
            return 'safety_compliance'
        elif any(word in query_lower for word in ['maintenance', 'repair']):
            print(f"🔧 DEBUG: Detected maintenance_inquiry")
            return 'maintenance_inquiry'
        elif any(word in query_lower for word in ['fuel', 'gas']):
            print(f"🔧 DEBUG: Detected fuel_management")
            return 'fuel_management'
        elif any(word in query_lower for word in ['route', 'navigation']):
            print(f"🔧 DEBUG: Detected route_planning")
            return 'route_planning'
        else:
            print(f"🔧 DEBUG: Detected general_inquiry")
            return 'general_inquiry'
    
    def cleanup_sessions(self):
        """Clean up expired sessions"""
        self.conversation_memory.cleanup_expired_sessions()

# Global chatbot instance
chatbot = None

def initialize_chatbot(test_mode: bool = False):
    """Initialize the global chatbot instance"""
    global chatbot
    
    # Base path
    base_path = "/home/kshitij/Downloads/Hackathon motive/Motive_Hackathon_Chatbot/motive-chatbot"
    
    # Try multiple possible paths for the data files
    kg_paths = [
        os.path.join(base_path, "backend/data/processed/fleet_knowledge_graph.gml"),
        os.path.join(base_path, "backend/data/processed/fleet_knowledge_graph.json"),
        os.path.join(base_path, "data/processed/fleet_knowledge_graph.gml"),
        os.path.join(base_path, "data/processed/fleet_knowledge_graph.json"),
        os.path.join(base_path, "../data/processed/fleet_knowledge_graph.gml"),
        os.path.join(base_path, "../data/processed/fleet_knowledge_graph.json"),
        "backend/data/processed/fleet_knowledge_graph.gml",
        "backend/data/processed/fleet_knowledge_graph.json",
        "data/processed/fleet_knowledge_graph.gml",
        "data/processed/fleet_knowledge_graph.json"
    ]
    
    rag_paths = [
        os.path.join(base_path, "backend/data/processed/web_content_processed.json"),
        os.path.join(base_path, "data/processed/web_content_processed.json"),
        os.path.join(base_path, "../data/processed/web_content_processed.json"),
        "backend/data/processed/web_content_processed.json",
        "data/processed/web_content_processed.json"
    ]
    
    # Find existing files
    kg_path = None
    for path in kg_paths:
        if os.path.exists(path):
            kg_path = path
            logger.info(f"Found Knowledge Graph at: {path}")
            break
    
    rag_path = None  
    for path in rag_paths:
        if os.path.exists(path):
            rag_path = path
            logger.info(f"Found RAG data at: {path}")
            break
    
    if not kg_path:
        logger.warning("Knowledge Graph file not found, using empty graph")
    
    if not rag_path:
        logger.warning("RAG data file not found, using empty documents")
    
    chatbot = CompleteFleetChatbot(kg_path, rag_path, test_mode=test_mode)
    return chatbot

# Test function
async def test_chatbot():
    """Test the complete chatbot system"""
    
    print("🚀 Initializing Complete Fleet Chatbot System...")
    bot = initialize_chatbot()
    
    # Test queries
    test_queries = [
        "What are the ELD compliance requirements for our fleet?",
        "How can I track driver hours and ensure they don't exceed limits?",
        "I need help with vehicle maintenance scheduling",
        "What safety protocols should we follow during bad weather?",
        "Can you analyze our fuel efficiency trends?",
        "Follow up: What about the cost implications?"
    ]
    
    session_id = str(uuid.uuid4())
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{'='*60}")
        print(f"Test Query {i}: {query}")
        print(f"{'='*60}")
        
        response = await bot.process_query(query, session_id)
        
        print(f"🤖 Response: {response['response'][:200]}...")
        print(f"👤 Persona: {response['persona']}")
        print(f"📊 Confidence: {response['confidence']:.2f}")
        print(f"🔍 Query Type: {response['query_type']}")
        print(f"📚 RAG Sources: {response['rag_sources']}")
        print(f"🌐 KG Relationships: {response['kg_relationships']}")
        print(f"💬 Conversation Turn: {response['conversation_turns']}")
    
    # Show session summary
    print(f"\n{'='*60}")
    print("SESSION SUMMARY")
    print(f"{'='*60}")
    summary = bot.get_session_summary(session_id)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    asyncio.run(test_chatbot())
