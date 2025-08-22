import json
import os
from typing import List, Dict, Any
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
from rank_bm25 import BM25Okapi

class FleetRAGSystem:
    """Production-ready RAG system for Motive Fleet Management queries"""
    
    def __init__(self):
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.vector_index = None
        self.documents = []
        self.document_embeddings = None
        self.bm25 = None
        self.page_mapping = {}
        
    def load_data(self, processed_data_path="../data/processed/web_content_processed.json"):
        """Load processed Motive website data"""
        try:
            print(f"🔄 Loading fleet management data from: {processed_data_path}")
            
            with open(processed_data_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            pages = data['pages']
            
            # Prepare documents for RAG
            self.documents = []
            self.page_mapping = {}
            
            for page_key, page_data in pages.items():
                doc = {
                    'id': len(self.documents),
                    'page_key': page_key,
                    'content': page_data['content'],
                    'word_count': page_data['word_count'],
                    'tags': page_data.get('tags', []),
                    'url': page_key.replace('URL:', '').strip() if 'URL:' in page_key else page_key
                }
                self.documents.append(doc)
                self.page_mapping[len(self.documents) - 1] = page_key
            
            print(f"✅ Loaded {len(self.documents)} fleet management documents")
            return True
            
        except Exception as e:
            print(f"❌ Error loading data: {str(e)}")
            return False
    
    def build_index(self):
        """Build vector and BM25 indices for retrieval"""
        if not self.documents:
            print("❌ No documents loaded. Please load data first.")
            return False
        
        try:
            print(f"🔄 Building retrieval indices...")
            
            # Extract content for indexing
            contents = [doc['content'] for doc in self.documents]
            
            # Build vector index
            print("   📊 Creating embeddings...")
            embeddings = self.embedding_model.encode(contents, show_progress_bar=True)
            
            # Create FAISS index
            dimension = embeddings.shape[1]
            self.vector_index = faiss.IndexFlatIP(dimension)  # Inner product for similarity
            
            # Normalize embeddings for cosine similarity
            faiss.normalize_L2(embeddings)
            self.vector_index.add(embeddings.astype(np.float32))
            self.document_embeddings = embeddings
            
            # Build BM25 index
            print("   🔍 Building BM25 index...")
            tokenized_docs = [doc.split() for doc in contents]
            self.bm25 = BM25Okapi(tokenized_docs)
            
            print(f"✅ Successfully built indices for {len(self.documents)} documents")
            return True
            
        except Exception as e:
            print(f"❌ Error building index: {str(e)}")
            return False
    
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for relevant documents using hybrid retrieval"""
        if not self.vector_index or not self.bm25:
            print("❌ Indices not built. Please build indices first.")
            return []
        
        try:
            # Vector search
            query_embedding = self.embedding_model.encode([query])
            faiss.normalize_L2(query_embedding)
            
            vector_scores, vector_indices = self.vector_index.search(
                query_embedding.astype(np.float32), top_k * 2
            )
            
            # BM25 search
            bm25_scores = self.bm25.get_scores(query.split())
            bm25_indices = np.argsort(bm25_scores)[::-1][:top_k * 2]
            
            # Combine and rank results
            combined_results = {}
            
            # Add vector search results
            for i, (score, doc_idx) in enumerate(zip(vector_scores[0], vector_indices[0])):
                if doc_idx < len(self.documents):
                    combined_results[doc_idx] = {
                        'document': self.documents[doc_idx],
                        'vector_score': float(score),
                        'bm25_score': 0.0,
                        'combined_score': float(score) * 0.7  # Weight vector search higher
                    }
            
            # Add BM25 results
            for doc_idx in bm25_indices:
                if doc_idx < len(self.documents):
                    bm25_score = bm25_scores[doc_idx]
                    if doc_idx in combined_results:
                        combined_results[doc_idx]['bm25_score'] = float(bm25_score)
                        combined_results[doc_idx]['combined_score'] += float(bm25_score) * 0.3
                    else:
                        combined_results[doc_idx] = {
                            'document': self.documents[doc_idx],
                            'vector_score': 0.0,
                            'bm25_score': float(bm25_score),
                            'combined_score': float(bm25_score) * 0.3
                        }
            
            # Sort by combined score and return top_k
            sorted_results = sorted(
                combined_results.values(), 
                key=lambda x: x['combined_score'], 
                reverse=True
            )[:top_k]
            
            return sorted_results
            
        except Exception as e:
            print(f"❌ Error during search: {str(e)}")
            return []
    
    def get_context_for_query(self, query: str, max_tokens: int = 2000) -> str:
        """Get relevant context for a fleet management query"""
        results = self.search(query, top_k=5)
        
        context_parts = []
        current_tokens = 0
        
        for result in results:
            doc = result['document']
            content = doc['content']
            
            # Estimate token count (rough approximation)
            estimated_tokens = len(content.split()) * 1.3
            
            if current_tokens + estimated_tokens > max_tokens:
                break
            
            # Add source information for fleet context
            source_info = f"Source: {doc['url']}"
            if doc['tags']:
                source_info += f" | Fleet Topics: {', '.join(doc['tags'][:3])}"
            
            context_part = f"{source_info}\n{content}\n---"
            context_parts.append(context_part)
            current_tokens += estimated_tokens
        
        return "\n\n".join(context_parts)
    
    def get_stats(self):
        """Get statistics about the loaded data"""
        if not self.documents:
            return "No data loaded"
        
        total_docs = len(self.documents)
        total_words = sum(doc['word_count'] for doc in self.documents)
        avg_words = total_words / total_docs
        
        # Count documents by fleet-related tags
        tag_counts = {}
        for doc in self.documents:
            for tag in doc['tags']:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        
        stats = f"""
📊 Fleet Management RAG System Stats:
   📄 Total Documents: {total_docs}
   📝 Total Words: {total_words:,}
   📏 Average Words per Document: {avg_words:.0f}
   
🏷️  Top Fleet Management Topics:
"""
        for tag, count in top_tags:
            stats += f"   • {tag}: {count} documents\n"
        
        return stats

if __name__ == "__main__":
    print("🚚 Fleet Management RAG System")
    print("=" * 40)
    
    # Initialize RAG system
    rag = FleetRAGSystem()
    
    # Load data and build indices
    if rag.load_data() and rag.build_index():
        print(rag.get_stats())
        print("\n✅ RAG system ready for integration!")
    else:
        print("❌ Failed to initialize RAG system")
