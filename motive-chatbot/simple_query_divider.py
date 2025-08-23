"""
Simple Query Divider + RAG + KG Integration
1. Divide queries into subqueries + identify persona
2. Send subqueries to RAG and KG systems
3. Print RAG and KG responses
"""

import json
import os
import numpy as np
import networkx as nx
import google.generativeai as genai
from typing import List, Dict
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Configure Gemini API
genai.configure(api_key=os.getenv('GEMINI_API_KEY'))

class FleetKnowledgeGraph:
    """Knowledge Graph for fleet management data"""
    
    def __init__(self, graph_path: str = None):
        self.graph = nx.Graph()
        if graph_path and os.path.exists(graph_path):
            self.load_graph(graph_path)
    
    def load_graph(self, graph_path: str):
        """Load knowledge graph from file"""
        if not graph_path or not os.path.exists(graph_path):
            print(f"⚠️ Knowledge graph file not found: {graph_path}")
            return
            
        try:
            if graph_path.endswith('.json'):
                with open(graph_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                self.graph = nx.Graph()
                nodes_data = data.get('nodes', {})
                
                # Add nodes
                for node_id, node_attrs in nodes_data.items():
                    if isinstance(node_attrs, dict):
                        self.graph.add_node(node_id, **node_attrs)
                    else:
                        self.graph.add_node(node_id)
                
                # Add edges - check both formats
                edges_data = data.get('edges', [])
                relationships_data = data.get('relationships', [])
                
                # Handle edges format: [["source", "target", {"relation": "type"}], ...]
                for edge_data in edges_data:
                    if isinstance(edge_data, list) and len(edge_data) >= 2:
                        source = edge_data[0]
                        target = edge_data[1]
                        edge_attrs = edge_data[2] if len(edge_data) > 2 and isinstance(edge_data[2], dict) else {}
                        
                        rel_type = edge_attrs.get('relation', edge_attrs.get('relationship', 'related'))
                        confidence = edge_attrs.get('confidence', 0.5)
                        
                        if source and target:
                            self.graph.add_edge(source, target, 
                                              relationship=rel_type, 
                                              confidence=confidence)
                
                # Handle relationships format: [{"from": "source", "to": "target"}, ...]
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
            
            print(f"✅ Loaded knowledge graph with {self.graph.number_of_nodes()} nodes and {self.graph.number_of_edges()} edges")
        except Exception as e:
            print(f"❌ Error loading knowledge graph: {e}")
            self.graph = nx.Graph()
    
    def find_related_entities(self, entity: str, max_hops: int = 2) -> List[tuple]:
        """Find entities related to given entity"""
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
        
        return related[:10]  # Limit results
    
    def search_kg(self, subqueries: List[str]) -> Dict[str, any]:
        """Search KG for relevant entities based on subqueries"""
        results = {
            'entities_found': [],
            'relationships': [],
            'total_entities': 0
        }
        
        all_entities = set()
        
        for subquery in subqueries:
            # Simple entity matching based on query words
            query_words = subquery.lower().split()
            for word in query_words:
                # Find entities that contain this word
                matching_entities = [entity for entity in self.graph.nodes() 
                                   if word in entity.lower()]
                
                for entity in matching_entities[:3]:  # Top 3 per word
                    all_entities.add(entity)
                    
                    # Get relationships for this entity
                    related = self.find_related_entities(entity, max_hops=1)
                    for rel in related[:2]:  # Top 2 relationships per entity
                        results['relationships'].append({
                            'from': entity,
                            'to': rel[0],
                            'type': rel[1],
                            'confidence': rel[2]
                        })
        
        results['entities_found'] = list(all_entities)
        results['total_entities'] = len(all_entities)
        
        return results

class FleetRAGSystem:
    """RAG system for fleet management documents"""
    
    def __init__(self, processed_data_path: str):
        self.documents = []
        self.embeddings = None
        self.bm25 = None
        self.encoder = None
        
        # Load processed data
        self.load_data(processed_data_path)
        self.build_indices()
    
    def load_data(self, data_path: str):
        """Load processed documents"""
        if not data_path or not os.path.exists(data_path):
            print(f"⚠️ RAG data file not found: {data_path}")
            self.documents = []
            return
            
        try:
            with open(data_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if 'documents' in data:
                self.documents = data['documents']
            elif 'pages' in data:
                pages = data['pages']
                self.documents = []
                for page_id, page_data in pages.items():
                    if isinstance(page_data, dict) and 'content' in page_data:
                        doc = {
                            'content': page_data['content'],
                            'metadata': {
                                'page_id': page_id,
                                'word_count': page_data.get('word_count', 0)
                            }
                        }
                        self.documents.append(doc)
            else:
                if isinstance(data, list):
                    self.documents = data
                else:
                    self.documents = []
                    
            print(f"✅ Loaded {len(self.documents)} documents for RAG")
        except Exception as e:
            print(f"❌ Error loading RAG data: {e}")
            self.documents = []
    
    def build_indices(self):
        """Build search indices"""
        if not self.documents:
            print("⚠️ No documents to build indices for")
            return
        
        print(f"🔧 Building indices for {len(self.documents)} documents...")
        
        # Build BM25 index (keyword search)
        try:
            texts = [doc['content'] for doc in self.documents]
            max_length = 1000
            texts = [text[:max_length] if len(text) > max_length else text for text in texts]
            tokenized_docs = [text.lower().split() for text in texts]
            self.bm25 = BM25Okapi(tokenized_docs)
            print("✅ Built BM25 index successfully")
        except Exception as e:
            print(f"❌ Error building BM25 index: {e}")
        
        # Build semantic embeddings (like complete chatbot system)
        try:
            print("🔧 Loading sentence transformer...")
            self.encoder = SentenceTransformer('all-MiniLM-L6-v2')
            print("✅ Loaded sentence transformer")
            
            # Build embeddings in batches to avoid memory issues (like complete system)
            texts = [doc['content'] for doc in self.documents]
            max_length = 1000
            texts = [text[:max_length] if len(text) > max_length else text for text in texts]
            
            # Process in smaller batches
            batch_size = 100
            embeddings_list = []
            
            for i in range(0, len(texts), batch_size):
                batch_texts = texts[i:i+batch_size]
                print(f"🔧 Processing embedding batch {i//batch_size + 1}/{(len(texts) + batch_size - 1)//batch_size}")
                
                try:
                    batch_embeddings = self.encoder.encode(batch_texts, batch_size=32, show_progress_bar=False)
                    embeddings_list.append(batch_embeddings)
                except Exception as e:
                    print(f"❌ Error processing batch {i//batch_size + 1}: {e}")
                    # Create zero embeddings as fallback
                    batch_embeddings = np.zeros((len(batch_texts), 384))  # MiniLM dimension
                    embeddings_list.append(batch_embeddings)
            
            if embeddings_list:
                self.embeddings = np.vstack(embeddings_list)
                print("✅ Built semantic embeddings successfully")
            else:
                self.embeddings = None
                print("⚠️ No embeddings created")
                
        except Exception as e:
            print(f"⚠️ Could not build semantic embeddings: {e}")
            self.embeddings = None
    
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
                    'content': self.documents[idx]['content'][:300] + "...",
                    'score': float(scores[idx]),
                    'metadata': self.documents[idx].get('metadata', {})
                })
        
        return results
    
    def semantic_search(self, query: str, top_k: int = 5) -> List[Dict]:
        """Semantic search using embeddings"""
        if self.embeddings is None or self.encoder is None:
            return []
        
        query_embedding = self.encoder.encode([query])
        similarities = np.dot(self.embeddings, query_embedding.T).flatten()
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            results.append({
                'content': self.documents[idx]['content'][:300] + "...",
                'metadata': self.documents[idx].get('metadata', {}),
                'score': float(similarities[idx])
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
    
    def search_rag(self, subqueries: List[str]) -> Dict[str, any]:
        """Search RAG for relevant documents based on subqueries using hybrid search"""
        results = {
            'documents_found': [],
            'total_documents': 0,
            'search_results': []
        }
        
        all_docs = []
        
        for subquery in subqueries:
            # Use hybrid search (semantic + keyword) for each subquery
            docs = self.hybrid_search(subquery, top_k=3)
            for doc in docs:
                doc['subquery'] = subquery
                all_docs.append(doc)
        
        # Deduplicate and sort by score
        seen_content = set()
        unique_docs = []
        for doc in all_docs:
            content_snippet = doc['content'][:100]
            if content_snippet not in seen_content:
                seen_content.add(content_snippet)
                unique_docs.append(doc)
        
        # Sort by score and take top results
        unique_docs.sort(key=lambda x: x['score'], reverse=True)
        results['documents_found'] = unique_docs[:5]  # Top 5 documents
        results['total_documents'] = len(unique_docs)
        results['search_results'] = [{'query': doc['subquery'], 'score': doc['score']} for doc in unique_docs[:5]]
        
        return results

class SimpleQueryDivider:
    """Simple class that calls LLM to divide queries into subqueries + integrates RAG & KG"""
    
    def __init__(self):
        # Initialize Gemini model
        self.model = genai.GenerativeModel('gemini-2.0-flash')
        
        # Multi-turn conversation memory
        self.conversations = {}  # session_id -> list of {query, response} pairs
        
        # Initialize RAG and KG systems
        base_path = "/home/kshitij/Downloads/Hackathon motive/Motive_Hackathon_Chatbot"
        
        # Find KG file - correct paths
        kg_paths = [
            os.path.join(base_path, "data/processed/fleet_knowledge_graph.json"),
            os.path.join(base_path, "motive-chatbot/backend/data/processed/fleet_knowledge_graph.json"),
            os.path.join(base_path, "motive-chatbot/data/processed/fleet_knowledge_graph.json")
        ]
        kg_path = None
        for path in kg_paths:
            if os.path.exists(path):
                kg_path = path
                print(f"✅ Found KG file at: {path}")
                break
        
        # Find RAG file - correct paths
        rag_paths = [
            os.path.join(base_path, "data/processed/web_content_processed.json"),
            os.path.join(base_path, "motive-chatbot/backend/data/processed/web_content_processed.json"),
            os.path.join(base_path, "motive-chatbot/data/processed/web_content_processed.json")
        ]
        rag_path = None
        for path in rag_paths:
            if os.path.exists(path):
                rag_path = path
                print(f"✅ Found RAG file at: {path}")
                break
        
        # Initialize systems with error handling
        print(f"🔧 Initializing KG with path: {kg_path}")
        self.kg_system = FleetKnowledgeGraph(kg_path)
        
        print(f"🔧 Initializing RAG with path: {rag_path}")
        self.rag_system = FleetRAGSystem(rag_path)
        
        print("✅ Simple Query Divider + RAG + KG initialized (Real Gemini mode)")
    
    def process_query(self, user_prompt: str, session_id: str = None) -> Dict[str, any]:
        """
        COMPLETE PIPELINE WITH MULTI-TURN SUPPORT:
        1. Build conversation context from previous turns
        2. LLM divides query into subqueries + identifies persona (with context)
        3. ALWAYS run RAG search for subqueries  
        4. ALWAYS run KG search for subqueries
        5. Generate 3-4 humanized response variants using all data + context
        6. Select perfect answer and save to conversation memory
        """
        
        # Multi-turn conversation support
        if not session_id:
            session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        conversation_history = self.conversations.get(session_id, [])
        
        # Build conversation context
        context_prompt = user_prompt
        if conversation_history:
            context_info = "\n🔄 CONVERSATION CONTEXT:\n"
            for i, turn in enumerate(conversation_history[-2:], 1):  # Last 2 turns for context
                context_info += f"Previous Q{i}: {turn['query']}\nPrevious A{i}: {turn['response'][:100]}...\n"
            context_prompt = context_info + f"\n🔍 CURRENT QUERY: {user_prompt}"
        
        print(f"\n🔍 STEP 1: QUERY ANALYSIS{' (Multi-turn)' if conversation_history else ''}")
        print(f"Original Query: '{user_prompt}'")
        if conversation_history:
            print(f"💬 Previous Context: {len(conversation_history)} turns")
        
        # Step 1: Get subqueries and persona from LLM (with conversation context)
        analysis = self._llm_analyze_query(context_prompt)
        
        print(f"📊 ANALYSIS RESULT:")
        print(f"  - Original: {user_prompt}")
        print(f"  - Persona: {analysis['persona']}")
        print(f"  - Subqueries: {analysis['subqueries']}")
        print(f"  - Total: {analysis['total_subqueries']}")
        
        print(f"\n🔍 STEP 2: RAG SEARCH (ALWAYS)")
        
        # Step 2: ALWAYS run RAG search for all subqueries
        rag_results = self.rag_system.search_rag(analysis['subqueries'])
        
        print(f"📚 RAG RESULTS:")
        print(f"  - Total Documents Found: {rag_results['total_documents']}")
        print(f"  - Top Documents: {len(rag_results['documents_found'])}")
        for i, doc in enumerate(rag_results['documents_found'][:3], 1):
            print(f"    {i}. Score: {doc['score']:.2f} | Content: {doc['content'][:80]}...")
        
        print(f"\n🔍 STEP 3: KG SEARCH (ALWAYS)")
        
        # Step 3: ALWAYS run KG search for all subqueries
        kg_results = self.kg_system.search_kg(analysis['subqueries'])
        
        print(f"🌐 KG RESULTS:")
        print(f"  - Total Entities Found: {kg_results['total_entities']}")
        print(f"  - Entities: {kg_results['entities_found'][:5]}")
        print(f"  - Relationships: {len(kg_results['relationships'])}")
        for i, rel in enumerate(kg_results['relationships'][:3], 1):
            print(f"    {i}. {rel['from']} --[{rel['type']}]--> {rel['to']} (conf: {rel['confidence']:.2f})")
        
        print(f"\n🔍 STEP 4: GENERATE RESPONSE VARIANTS")
        
        # Step 4: Generate 3-4 humanized response variants using ALL data
        response_variants = self._generate_response_variants(
            original_query=user_prompt,
            persona=analysis['persona'],
            subqueries=analysis['subqueries'],
            rag_results=rag_results['documents_found'],
            kg_results=kg_results
        )
        
        print(f"🤖 RESPONSE VARIANTS GENERATED:")
        for i, variant in enumerate(response_variants, 1):
            print(f"  {i}. [{variant.get('focus', 'general')}] {variant['response'][:80]}...")
        
        print(f"\n🔍 STEP 5: SELECT PERFECT FINAL ANSWER")
        
        # Step 5: Let Gemini select/combine variants into perfect final answer
        perfect_answer = self._select_perfect_answer(
            original_query=user_prompt,
            persona=analysis['persona'],
            response_variants=response_variants
        )
        
        print(f"✨ PERFECT ANSWER SELECTED:")
        print(f"  Selected from: {perfect_answer.get('selected_variants', 'unknown')}")
        print(f"  Reasoning: {perfect_answer.get('reasoning', 'No reasoning provided')[:100]}...")
        print(f"  Final Answer: {perfect_answer.get('final_answer', 'No answer')[:100]}...")
        
        # Step 6: Combine everything in final result
        final_result = {
            "original_query": user_prompt,
            "persona": analysis['persona'],
            "subqueries": analysis['subqueries'],
            "total_subqueries": analysis['total_subqueries'],
            "rag_results": rag_results,
            "kg_results": kg_results,
            "response_variants": response_variants,
            "total_variants": len(response_variants),
            "perfect_answer": perfect_answer,
            "processing_complete": True
        }
        
        print(f"\n✅ PIPELINE COMPLETE")
        print(f"📊 SUMMARY:")
        print(f"  - Subqueries: {len(analysis['subqueries'])}")
        print(f"  - RAG Documents: {rag_results['total_documents']}")
        print(f"  - KG Entities: {kg_results['total_entities']}")
        print(f"  - KG Relationships: {len(kg_results['relationships'])}")
        print(f"  - Response Variants: {len(response_variants)}")
        
        # Save conversation to memory for multi-turn context
        perfect_answer = final_result.get('perfect_answer', {})
        final_response = perfect_answer.get('final_answer', 'No response generated')
        
        if session_id not in self.conversations:
            self.conversations[session_id] = []
        
        self.conversations[session_id].append({
            'query': user_prompt,
            'response': final_response,
            'persona': analysis['persona']
        })
        
        # Keep only last 5 turns to prevent memory bloat
        if len(self.conversations[session_id]) > 5:
            self.conversations[session_id] = self.conversations[session_id][-5:]
        
        # Add session_id to result
        final_result['session_id'] = session_id
        
        return final_result
    
    def _generate_response_variants(self, original_query, persona, subqueries, rag_results, kg_results):
        """Generate 3-4 humanized response variants using Gemini with built-in search"""
        
        # Prepare RAG context
        rag_context = ""
        if rag_results:
            rag_context = "\n".join([
                f"Document {i+1} (Score: {doc['score']:.2f}): {doc['content'][:400]}..."
                for i, doc in enumerate(rag_results[:5])
            ])
        else:
            rag_context = "No relevant RAG documents found."
        
        # Prepare KG context
        kg_context = ""
        if kg_results['entities_found']:
            kg_context += f"Entities: {', '.join(kg_results['entities_found'][:10])}\n"
        if kg_results['relationships']:
            kg_context += "Relationships:\n" + "\n".join([
                f"- {rel['from']} --[{rel['type']}]--> {rel['to']} (conf: {rel['confidence']:.2f})"
                for rel in kg_results['relationships'][:8]
            ])
        if not kg_context:
            kg_context = "No relevant KG entities or relationships found."
        
        prompt = f"""You are a fleet-management expert assistant. Use the inputs below and generate **3–4 compact, humanized response variants** that directly answer only what the user asked.

INPUTS:

* USER QUERY: `{original_query}`
* PERSONA: `{persona}`
* SUB-QUERIES: `{', '.join(subqueries)}`
* RAG DOCUMENTS: `{rag_context}`
* KNOWLEDGE GRAPH: `{kg_context}`

INSTRUCTIONS (follow exactly):

1. Use RAG & KG sources to provide comprehensive answers about Motive's products and services.
2. For basic fleet management and product feature questions, use your extensive knowledge. **SPECIFIC MOTIVE KNOWLEDGE**: 
   - Motive AI Dashcams have Quick Capture buttons for manual recording (60-second clips: 30 sec before + 30 sec after)
   - ELD solutions are compliant with US and Canadian mandates
   - Dashcams detect unsafe behaviors like cell phone use, drowsy driving
   - Forward collision warnings and coaching features are available
   Only use the fallback "Information not available" for truly obscure or confidential details.
3. Produce **exactly 3 or 4** variants. No more, no fewer.
4. Each variant must be:

   * 1-2 short sentences (compact; ideally ≤25 words for single-turn, ≤20 words for multi-turn).
   * Humanized and conversational — written **to sound like a human**, not an AI: avoid phrases like "As an AI," "I recommend searching online," or robotic templates; use natural language, occasional contractions, varied sentence openings, and plain professional tone.
   * Direct, actionable where relevant, and limited to **only** the information requested (no extra background).
   * Focused differently (e.g., direct answer, quick action steps, short explanation, one-line recommendation).
   * **NO source citations, document references, or parenthetical citations** - write naturally like a human expert would speak.
5. Output **ONLY** a JSON array (no surrounding text) in this exact shape:

```json
[
  {{"variant": 1, "response": "compact response text", "focus": "direct_answer"}},
  {{"variant": 2, "response": "compact response text", "focus": "action_steps"}},
  {{"variant": 3, "response": "compact response text", "focus": "short_explanation"}},
  {{"variant": 4, "response": "compact response text", "focus": "optional_focus"}}
]
```

8. If fewer than 4 variants are produced, omit the variant objects beyond the count you choose (but still produce at least 3).
9. Do not include internal notes, debugging, or any extra keys. Do not use filler phrases like "I recommend searching online."
10. Keep tone professional, concise, and human-like (suitable for an operations dashboard reply).

Now generate the JSON array of 3–4 concise, human-sounding variants for the inputs above."""
        
        try:
            response = self.model.generate_content(prompt)
            content = response.text
            
            # Extract JSON array
            import re
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                variants = json.loads(json_match.group())
                return variants
            else:
                # Fallback
                return [
                    {"variant": 1, "response": f"Based on the available data from a {persona} perspective, I can help you with {original_query}. Let me search for more specific information.", "focus": "general"}
                ]
                
        except Exception as e:
            print(f"❌ Error generating response variants: {e}")
            return [
                {"variant": 1, "response": f"I can assist with your query from a {persona} perspective. Let me find the most current information to provide you with accurate details.", "focus": "fallback"}
            ]
    
    def _select_perfect_answer(self, original_query, persona, response_variants):
        """Let Gemini analyze all variants and select/combine into perfect final answer"""
        
        # Prepare variants for analysis
        variants_text = ""
        for i, variant in enumerate(response_variants, 1):
            variants_text += f"VARIANT {i} [{variant.get('focus', 'general')}]:\n{variant.get('response', 'No response')}\n\n"
        
        prompt = f"""You are an expert assistant whose job is to select and refine the best single answer from multiple response variants.

INPUTS (replace placeholders exactly):

* ORIGINAL_USER_QUERY: "{original_query}"
* USER_PERSONA: {persona}
* AVAILABLE_RESPONSE_VARIANTS: {variants_text}

OUTPUT (must be the only content returned, valid JSON with these keys):
{{
"selected_variants": "comma-separated list of variant numbers that contributed (e.g. \"1,3\")",
"reasoning": "one short sentence (≤25 words) explaining why these variants were chosen",
"final_answer": "compact humanized answer (≤60 words) that directly resolves the original query, written in the USER_PERSONA voice with NO source citations or document references",
"confidence": "high|medium|low",
"search_used": "false"
}}

RULES (follow exactly):

1. Use the AVAILABLE_RESPONSE_VARIANTS and pick the best elements from each — do not invent new facts.
2. Create natural, conversational responses that sound like a human expert would speak - **NO citations, document references, or parenthetical sources**.
3. Only use "Information not available" for truly confidential or highly specific internal details. For standard product features and capabilities, provide factual answers.
4. Keep `final_answer` compact (≤25 words for evaluation), conversational and human-sounding (no "As an AI" or robotic templates), and aligned with USER_PERSONA. Prioritize directness over explanation.
5. `reasoning` must be concise and factual (no internal notes). `selected_variants` must list only numbers corresponding to the provided variants.
6. Output only the JSON object above. No extra keys, text, or commentary.
7. Always set `search_used` to `false` since we're using RAG/KG sources.
8. Set `confidence` to `high` if all facts are verified in RAG/KG sources; `medium` if majority verified and minor uncertainties remain; `low` only if significant uncertainties exist but you still provide a best-effort answer.

Now perform the task for the given inputs and return the single JSON object."""
        
        try:
            response = self.model.generate_content(prompt)
            content = response.text
            
            # Extract JSON object
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                perfect_answer = json.loads(json_match.group())
                return perfect_answer
            else:
                # Fallback
                return {
                    "selected_variants": "1",
                    "reasoning": "Using first variant as fallback",
                    "final_answer": response_variants[0].get('response', 'I can help you with your query.'),
                    "confidence": "medium",
                    "search_used": "unknown"
                }
                
        except Exception as e:
            print(f"❌ Error selecting perfect answer: {e}")
            return {
                "selected_variants": "fallback",
                "reasoning": "Error occurred during selection",
                "final_answer": response_variants[0].get('response', 'I can assist with your query.') if response_variants else "I can help you with your question.",
                "confidence": "low",
                "search_used": "error"
            }
    
    def _llm_analyze_query(self, query: str) -> Dict[str, any]:
        """Use LLM to divide query into subqueries AND identify persona"""
        
        prompt = f"""You are a specialist assistant for fleet-management retrieval. Analyze the incoming user query (the text in `{query}`) and produce **only** a single valid JSON object (no extra text) with this exact shape:

{{
"subqueries": ["subquery 1", "subquery 2"],
"persona": "fleet_manager|compliance_officer|driver_support|technical_expert|safety_advisor|analytics_specialist"
}}

Rules & guidance for producing **subqueries** (these will be used directly by RAG and KG retrieval):

* **IMPORTANT**: If conversation context is provided, use it to understand references like "that", "this", "those behaviors", "the study", etc.
* If the query is a simple greeting or one-line informal message (e.g., "Hello" or "Thanks"), return `["{query}"]`.
* Otherwise produce **2–3 focused, natural, search-optimized subqueries** that cover distinct retrieval needs (do not make unnecessary splits).
* **For follow-up questions**: Expand references using conversation context (e.g., "What about coaching?" becomes "Driver behavior coaching programs" if previous query was about driver safety).
* Each subquery must be a usable search/RAG prompt: short (6–18 words), specific, and include when relevant: key entities (VIN, vehicle ID, driver name), metrics (fuel, odometer), timeframes (last 30 days), locations, document types to search (maintenance logs, GPS traces, compliance records), and intent (diagnose, compare, explain).
* Prefer concrete terms and synonyms so document retrievers/KG queries can match: e.g. use "maintenance log", "DTC codes", "fuel consumption", "trip GPS", "hours-of-service".
* Avoid vague or open-ended splits. Do not include internal notes or JSON outside the required object.

Rules for **persona** selection (pick exactly one):

* Choose the single role that most likely issued the query from:
  `fleet_manager`, `compliance_officer`, `driver_support`, `technical_expert`, `safety_advisor`, `analytics_specialist`.
* Use the role mapping:

  * `fleet_manager`: ops, costs, utilization, scheduling, vendor/contract questions
  * `compliance_officer`: regulations, audits, legal/inspection records, certifications
  * `driver_support`: driver instructions, training, immediate help, claim/report from driver
  * `technical_expert`: system/telemetry issues, integrations, error codes, APIs, DTCs
  * `safety_advisor`: accident/incident, risk mitigation, policy, driver behaviour
  * `analytics_specialist`: metrics, reports, model results, trend analysis, KPIs

Formatting and strictness:

* Output **only** the JSON object exactly as specified. No explanation, no trailing commas, no extra keys.
* Keep `subqueries` natural-language and directly usable by a search engine or KG query builder.
* If ambiguous, choose the most likely persona (no "unknown") and produce the best 2–3 subqueries that maximize recall for RAG/KG.

Now analyze this query and return the JSON for `{query}`."""
        
        try:
            response = self.model.generate_content(prompt)
            content = response.text
            
            # Extract JSON object
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                analysis = json.loads(json_match.group())
                subqueries = analysis.get('subqueries', [query])[:3]  # Max 3 subqueries
                persona = analysis.get('persona', 'fleet_manager')
                
                return {
                    "original_query": query,
                    "subqueries": subqueries,
                    "persona": persona,
                    "total_subqueries": len(subqueries)
                }
            else:
                # Fallback
                return {
                    "original_query": query,
                    "subqueries": [query],
                    "persona": "fleet_manager",
                    "total_subqueries": 1
                }
                
        except Exception as e:
            print(f"Gemini Error: {e}")
            # Fallback
            return {
                "original_query": query,
                "subqueries": [query],
                "persona": "fleet_manager",
                "total_subqueries": 1
            }


# Global divider instance - initialized once
global_divider = None

def initialize_global_divider():
    """Initialize the global divider instance once"""
    global global_divider
    if global_divider is None:
        print("🔧 Initializing Global Query Divider (one-time setup)...")
        global_divider = SimpleQueryDivider()
        print("✅ Global Query Divider initialized and ready!")
    return global_divider

# Simple API function
def process_user_prompt(prompt: str) -> Dict[str, any]:
    """
    Main function: Complete pipeline with RAG and KG integration
    Uses global divider instance to avoid reinitializing systems
    """
    divider = initialize_global_divider()
    return divider.process_query(prompt)


# Test the system
if __name__ == "__main__":
    print("🚀 Testing Complete LLM Pipeline: Query Analysis + RAG + KG + Response Generation")
    print("=" * 80)
    
    # Test cases
    test_queries = [
        "Hello",
        "Who is ceo of motive?",
        "What vehicles are in our fleet?", 
        "What are the ELD compliance requirements and how do I check driver hours?",
        "How can I track driver performance and also check vehicle maintenance status?"
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n📝 TEST {i}")
        print("-" * 50)
        result = process_user_prompt(query)
        
        # Show response variants
        print(f"\n🤖 RESPONSE VARIANTS:")
        for j, variant in enumerate(result.get('response_variants', []), 1):
            print(f"  Variant {j} [{variant.get('focus', 'general')}]:")
            print(f"    {variant['response']}")
            print()
        
        print(f"✅ Pipeline completed for query {i}")
    
    print(f"\n🎉 Done! Complete LLM Integration: Query Division + Persona + RAG + KG + Response Generation")
