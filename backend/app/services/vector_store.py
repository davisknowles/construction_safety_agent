import chromadb
from chromadb.config import Settings
from typing import List, Dict, Optional, Any
import asyncio
from sentence_transformers import SentenceTransformer
import numpy as np
from langchain.text_splitter import RecursiveCharacterTextSplitter
from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logging import logger

class VectorStoreService:
    """Vector database service for RAG functionality"""
    
    def __init__(self):
        self.client = None
        self.collection = None
        self.embedding_model = None
        self.text_splitter = None
        self.openai_client = None
        self.is_initialized = False
    
    async def initialize(self):
        """Initialize ChromaDB and embedding model"""
        try:
            logger.info("Initializing vector store service")
            
            # Initialize ChromaDB client
            self.client = chromadb.PersistentClient(
                path=settings.CHROMA_PERSIST_DIRECTORY,
                settings=Settings(
                    allow_reset=True,
                    anonymized_telemetry=False
                )
            )
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=settings.CHROMA_COLLECTION_NAME,
                metadata={"description": "Safety documents and data"}
            )
            
            # Initialize embedding model and OpenAI client
            if settings.OPENAI_API_KEY:
                self.openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
                logger.info("Using OpenAI embeddings and chat completion")
            else:
                # Fallback to local sentence transformer
                self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
                logger.info("Using local sentence transformer embeddings")
            
            # Initialize text splitter
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP,
                length_function=len
            )
            
            self.is_initialized = True
            logger.info("Vector store service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize vector store: {e}")
            raise
    
    async def add_documents(self, documents: List[Dict[str, Any]]) -> bool:
        """Add documents to vector store"""
        try:
            if not self.is_initialized:
                await self.initialize()
            
            processed_docs = []
            embeddings = []
            metadatas = []
            ids = []
            
            for i, doc in enumerate(documents):
                # Split document into chunks
                chunks = self.text_splitter.split_text(doc.get('content', ''))
                
                for j, chunk in enumerate(chunks):
                    doc_id = f"{doc.get('id', f'doc_{i}')}_{j}"
                    
                    # Generate embedding
                    embedding = await self._generate_embedding(chunk)
                    
                    processed_docs.append(chunk)
                    embeddings.append(embedding)
                    ids.append(doc_id)
                    metadatas.append({
                        'source': doc.get('source', 'unknown'),
                        'title': doc.get('title', ''),
                        'chunk_index': j,
                        'document_type': doc.get('type', 'document'),
                        'timestamp': doc.get('timestamp', ''),
                        'department': doc.get('department', ''),
                        'tags': doc.get('tags', [])
                    })
            
            # Add to collection
            self.collection.add(
                embeddings=embeddings,
                documents=processed_docs,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Added {len(processed_docs)} document chunks to vector store")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            return False
    
    async def semantic_search(
        self, 
        query: str, 
        n_results: int = None,
        filter_metadata: Dict = None
    ) -> List[Dict]:
        """Perform semantic search"""
        try:
            if not self.is_initialized:
                await self.initialize()
            
            n_results = n_results or settings.MAX_SEARCH_RESULTS
            
            # Generate query embedding
            query_embedding = await self._generate_embedding(query)
            
            # Perform search
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=filter_metadata,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Format results
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    result = {
                        'content': doc,
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'similarity_score': 1 - results['distances'][0][i],  # Convert distance to similarity
                        'rank': i + 1
                    }
                    
                    # Only include results above similarity threshold
                    if result['similarity_score'] >= settings.SIMILARITY_THRESHOLD:
                        formatted_results.append(result)
            
            logger.info(f"Semantic search returned {len(formatted_results)} results")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Semantic search failed: {e}")
            return []
    
    async def semantic_search_with_context(
        self, 
        query: str, 
        context: Dict = None
    ) -> Dict:
        """Perform semantic search and generate contextual response"""
        try:
            # Perform semantic search
            search_results = await self.semantic_search(query)
            
            if not search_results:
                return {
                    "response": "I couldn't find relevant information to answer your question.",
                    "sources": [],
                    "confidence": 0.0
                }
            
            # Prepare context for LLM
            context_text = "\n\n".join([
                f"Source: {result['metadata'].get('source', 'Unknown')}\n{result['content']}"
                for result in search_results[:5]  # Top 5 results
            ])
            
            # Generate response using LLM
            if settings.OPENAI_API_KEY:
                response = await self._generate_llm_response(query, context_text, context)
            else:
                # Fallback to simple concatenation
                response = f"Based on the available information:\n\n{context_text}"
            
            return {
                "response": response,
                "sources": [
                    {
                        "source": result['metadata'].get('source', 'Unknown'),
                        "title": result['metadata'].get('title', ''),
                        "similarity_score": result['similarity_score']
                    }
                    for result in search_results
                ],
                "confidence": max([r['similarity_score'] for r in search_results]) if search_results else 0.0
            }
            
        except Exception as e:
            logger.error(f"Contextual search failed: {e}")
            return {
                "response": f"An error occurred while processing your query: {str(e)}",
                "sources": [],
                "confidence": 0.0
            }
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text"""
        try:
            if self.openai_client:
                # Use OpenAI embeddings
                response = await self.openai_client.embeddings.create(
                    model=settings.OPENAI_EMBEDDING_MODEL,
                    input=text
                )
                return response.data[0].embedding
            else:
                # Use local model
                embedding = self.embedding_model.encode(text)
                return embedding.tolist()
                
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            # Return zero vector as fallback
            return [0.0] * settings.EMBEDDING_DIMENSION
    
    async def _generate_llm_response(self, query: str, context: str, user_context: Dict = None) -> str:
        """Generate LLM response with context"""
        try:
            system_prompt = """You are a safety data analyst assistant. Use the provided context to answer questions about safety incidents, reports, and procedures. Be precise and cite sources when possible. If the context doesn't contain enough information, say so clearly."""
            
            user_prompt = f"""Context: {context}

Question: {query}

Please provide a comprehensive answer based on the context provided."""
            
            if self.openai_client:
                response = await self.openai_client.chat.completions.create(
                    model=settings.OPENAI_MODEL,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    max_tokens=settings.OPENAI_MAX_TOKENS,
                    temperature=settings.OPENAI_TEMPERATURE
                )
                
                return response.choices[0].message.content
            else:
                # Fallback when no OpenAI client
                return f"Based on the available information:\n\n{context[:1000]}..."
            
        except Exception as e:
            logger.error(f"LLM response generation failed: {e}")
            return f"I found relevant information but couldn't generate a proper response. Here's the raw context: {context[:500]}..."
    
    def is_healthy(self) -> bool:
        """Check if service is healthy"""
        return self.is_initialized and self.collection is not None
    
    async def cleanup(self):
        """Cleanup resources"""
        logger.info("Cleaning up vector store service")
        self.is_initialized = False
    
    async def get_collection_stats(self) -> Dict:
        """Get collection statistics"""
        try:
            if not self.is_initialized:
                return {"error": "Service not initialized"}
            
            count = self.collection.count()
            return {
                "document_count": count,
                "collection_name": settings.CHROMA_COLLECTION_NAME,
                "embedding_model": settings.OPENAI_EMBEDDING_MODEL if settings.OPENAI_API_KEY else "all-MiniLM-L6-v2"
            }
            
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {"error": str(e)}