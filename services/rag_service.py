
import logging
import json
from typing import List, Dict, Any
from services.knowledge_service import get_agricultural_knowledge

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleRAGService:
    """
    Simple RAG implementation using in-memory knowledge base
    For production, this would use a proper vector database like Pinecone/Weaviate
    """
    
    def __init__(self):
        self.knowledge_base = get_agricultural_knowledge()
        logger.info("RAG Service initialized with knowledge base")
    
    def retrieve_knowledge(self, query: str, region: str = "RW", max_results: int = 3) -> List[Dict[str, Any]]:
        """
        Retrieve relevant knowledge based on query
        Uses simple keyword matching for now
        """
        query_lower = query.lower()
        results = []
        
        for key, knowledge in self.knowledge_base.items():
            content = knowledge.get('content', '').lower()
            tags = knowledge.get('tags', [])
            
            # Score based on keyword matches
            score = 0
            for word in query_lower.split():
                if word in content:
                    score += 2
                if word in [tag.lower() for tag in tags]:
                    score += 3
            
            # Filter by region if specified
            if knowledge.get('region') == region or region == "ALL":
                if score > 0:
                    results.append({
                        'id': key,
                        'content': knowledge.get('content'),
                        'tags': tags,
                        'region': knowledge.get('region'),
                        'confidence': knowledge.get('confidence', 0.5),
                        'score': score
                    })
        
        # Sort by score and return top results
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:max_results]
    
    def get_context_for_chat(self, message: str, farm_data: Dict = None) -> str:
        """
        Get contextual information for chat responses
        """
        # Retrieve relevant knowledge
        knowledge_results = self.retrieve_knowledge(message)
        
        context_parts = []
        
        # Add farm context if available
        if farm_data:
            context_parts.append(f"Farm context: {farm_data}")
        
        # Add retrieved knowledge
        if knowledge_results:
            context_parts.append("Relevant agricultural knowledge:")
            for result in knowledge_results:
                context_parts.append(f"- {result['content']}")
        
        return "\n".join(context_parts)

# Global instance
rag_service = SimpleRAGService()
