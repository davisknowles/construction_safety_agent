from typing import Dict, List, Optional, Union, Literal
from pydantic import BaseModel
import re
import asyncio
from enum import Enum

from app.services.vector_store import VectorStoreService
from app.services.analytics_engine import AnalyticsEngine
from app.core.logging import logger

class QueryType(str, Enum):
    """Query type classification"""
    CONVERSATIONAL = "conversational"
    ANALYTICAL = "analytical"
    HYBRID = "hybrid"

class QueryIntent(BaseModel):
    """Query intent analysis result"""
    query_type: QueryType
    confidence: float
    reasoning: str
    suggested_engine: str
    extracted_entities: Dict[str, List[str]]

class QueryResult(BaseModel):
    """Unified query result"""
    query: str
    query_type: QueryType
    engine_used: str
    result: Union[Dict, List, str]
    metadata: Dict
    processing_time: float
    confidence: float

class QueryRouter:
    """Intelligent query router that directs queries to appropriate engines"""
    
    def __init__(self, vector_service: VectorStoreService):
        self.vector_service = vector_service
        self.analytics_engine = AnalyticsEngine()
        
        # Analytical keywords and patterns
        self.analytical_keywords = {
            'aggregations': ['average', 'mean', 'sum', 'total', 'count', 'maximum', 'minimum', 'median'],
            'temporal': ['monthly', 'quarterly', 'yearly', 'daily', 'weekly', 'trend', 'over time'],
            'comparisons': ['compare', 'versus', 'vs', 'difference', 'correlation', 'relationship'],
            'calculations': ['calculate', 'compute', 'determine', 'measure', 'analyze'],
            'metrics': ['rate', 'percentage', 'ratio', 'frequency', 'distribution', 'statistics']
        }
        
        # Conversational keywords
        self.conversational_keywords = {
            'questions': ['what', 'why', 'how', 'when', 'where', 'who'],
            'requests': ['explain', 'describe', 'summarize', 'tell me', 'show me'],
            'contextual': ['main', 'key', 'important', 'significant', 'notable']
        }
    
    async def analyze_query_intent(self, query: str) -> QueryIntent:
        """Analyze query to determine intent and routing"""
        query_lower = query.lower()
        
        # Calculate scores for different query types
        analytical_score = self._calculate_analytical_score(query_lower)
        conversational_score = self._calculate_conversational_score(query_lower)
        
        # Extract entities
        entities = self._extract_entities(query)
        
        # Determine query type based on scores
        if analytical_score > conversational_score and analytical_score > 0.6:
            query_type = QueryType.ANALYTICAL
            confidence = analytical_score
            engine = "analytics"
            reasoning = f"High analytical score ({analytical_score:.2f}). Contains calculation/aggregation patterns."
        elif conversational_score > analytical_score and conversational_score > 0.5:
            query_type = QueryType.CONVERSATIONAL
            confidence = conversational_score
            engine = "rag"
            reasoning = f"High conversational score ({conversational_score:.2f}). Contains question/explanation patterns."
        elif abs(analytical_score - conversational_score) < 0.2:
            query_type = QueryType.HYBRID
            confidence = max(analytical_score, conversational_score)
            engine = "hybrid"
            reasoning = "Balanced scores suggest hybrid approach needed."
        else:
            # Default to conversational for ambiguous queries
            query_type = QueryType.CONVERSATIONAL
            confidence = 0.5
            engine = "rag"
            reasoning = "Ambiguous query, defaulting to conversational processing."
        
        return QueryIntent(
            query_type=query_type,
            confidence=confidence,
            reasoning=reasoning,
            suggested_engine=engine,
            extracted_entities=entities
        )
    
    def _calculate_analytical_score(self, query: str) -> float:
        """Calculate analytical query score"""
        score = 0.0
        total_keywords = 0
        
        for category, keywords in self.analytical_keywords.items():
            category_matches = sum(1 for keyword in keywords if keyword in query)
            total_keywords += len(keywords)
            
            if category == 'calculations':
                score += category_matches * 0.3  # Higher weight for calculation keywords
            elif category == 'aggregations':
                score += category_matches * 0.25
            else:
                score += category_matches * 0.15
        
        # Look for numerical patterns
        if re.search(r'\b\d+\b', query):
            score += 0.1
        
        # Look for comparison operators
        if re.search(r'\b(greater|less|more|fewer|higher|lower|above|below)\b', query):
            score += 0.15
        
        return min(score, 1.0)
    
    def _calculate_conversational_score(self, query: str) -> float:
        """Calculate conversational query score"""
        score = 0.0
        
        for category, keywords in self.conversational_keywords.items():
            category_matches = sum(1 for keyword in keywords if keyword in query)
            
            if category == 'questions':
                score += category_matches * 0.25
            elif category == 'requests':
                score += category_matches * 0.2
            else:
                score += category_matches * 0.15
        
        # Boost score for question marks
        if '?' in query:
            score += 0.2
        
        # Look for subjective language
        subjective_words = ['opinion', 'think', 'believe', 'feel', 'suggest', 'recommend']
        if any(word in query for word in subjective_words):
            score += 0.15
        
        return min(score, 1.0)
    
    def _extract_entities(self, query: str) -> Dict[str, List[str]]:
        """Extract relevant entities from query"""
        entities = {
            'time_periods': [],
            'departments': [],
            'metrics': [],
            'safety_terms': []
        }
        
        # Time period extraction
        time_patterns = [
            r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\b',
            r'\b(q1|q2|q3|q4|quarter\s*\d)\b',
            r'\b(2023|2024|2025)\b',
            r'\b(last|past|previous)\s*(month|quarter|year|week)\b'
        ]
        
        for pattern in time_patterns:
            matches = re.findall(pattern, query.lower())
            entities['time_periods'].extend(matches)
        
        # Department extraction
        departments = ['safety', 'manufacturing', 'operations', 'maintenance', 'quality', 'hr', 'engineering']
        entities['departments'] = [dept for dept in departments if dept in query.lower()]
        
        # Safety-specific terms
        safety_terms = ['incident', 'accident', 'injury', 'hazard', 'risk', 'violation', 'near miss', 'training']
        entities['safety_terms'] = [term for term in safety_terms if term in query.lower()]
        
        return entities
    
    async def process_query(self, query: str, user_context: Dict = None) -> QueryResult:
        """Process query using appropriate engine(s)"""
        start_time = asyncio.get_event_loop().time()
        
        # Analyze query intent
        intent = await self.analyze_query_intent(query)
        logger.info(f"Query intent analysis: {intent.query_type} (confidence: {intent.confidence:.2f})")
        
        try:
            if intent.query_type == QueryType.ANALYTICAL:
                result = await self._process_analytical_query(query, intent, user_context)
            elif intent.query_type == QueryType.CONVERSATIONAL:
                result = await self._process_conversational_query(query, intent, user_context)
            else:  # HYBRID
                result = await self._process_hybrid_query(query, intent, user_context)
            
            processing_time = asyncio.get_event_loop().time() - start_time
            
            return QueryResult(
                query=query,
                query_type=intent.query_type,
                engine_used=intent.suggested_engine,
                result=result,
                metadata={
                    "intent_analysis": intent.dict(),
                    "user_context": user_context or {}
                },
                processing_time=processing_time,
                confidence=intent.confidence
            )
            
        except Exception as e:
            logger.error(f"Query processing failed: {e}")
            processing_time = asyncio.get_event_loop().time() - start_time
            
            return QueryResult(
                query=query,
                query_type=intent.query_type,
                engine_used="error",
                result={"error": str(e)},
                metadata={"intent_analysis": intent.dict()},
                processing_time=processing_time,
                confidence=0.0
            )
    
    async def _process_analytical_query(self, query: str, intent: QueryIntent, context: Dict) -> Dict:
        """Process query using analytics engine"""
        logger.info("Processing analytical query")
        return await self.analytics_engine.process_query(query, intent.extracted_entities, context)
    
    async def _process_conversational_query(self, query: str, intent: QueryIntent, context: Dict) -> Dict:
        """Process query using RAG engine"""
        logger.info("Processing conversational query")
        return await self.vector_service.semantic_search_with_context(query, context)
    
    async def _process_hybrid_query(self, query: str, intent: QueryIntent, context: Dict) -> Dict:
        """Process query using both engines and combine results"""
        logger.info("Processing hybrid query")
        
        # Run both engines in parallel
        analytical_task = asyncio.create_task(
            self._process_analytical_query(query, intent, context)
        )
        conversational_task = asyncio.create_task(
            self._process_conversational_query(query, intent, context)
        )
        
        analytical_result, conversational_result = await asyncio.gather(
            analytical_task, conversational_task, return_exceptions=True
        )
        
        # Combine results
        return {
            "hybrid_response": True,
            "analytical_insights": analytical_result if not isinstance(analytical_result, Exception) else None,
            "conversational_insights": conversational_result if not isinstance(conversational_result, Exception) else None,
            "combined_summary": "Hybrid processing completed - check both analytical and conversational insights."
        }