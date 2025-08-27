# agents/reranker_agent.py
from typing import Dict, Any, List
# This agent is a placeholder and doesn't call an LLM to save on complexity/cost.
# A real implementation might use a dedicated cross-encoder model.

class RerankerAgent:
    def run(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        retrieved_chunks = context.get('retrieved_chunks', [])
        if not retrieved_chunks or len(retrieved_chunks) <= 1:
            return {"reranked_chunks": retrieved_chunks}

        # Using simple keyword-based fallback reranking
        reranked_chunks = self._fallback_rerank(query, retrieved_chunks)
        
        return {"reranked_chunks": reranked_chunks}

    def _fallback_rerank(self, query: str, chunks: List[Dict]) -> List[Dict]:
        query_words = set(query.lower().split())

        def score_chunk(chunk):
            content_words = set(chunk.get('content', '').lower().split())
            return len(query_words.intersection(content_words))

        # Sort chunks by score, highest first
        sorted_chunks = sorted(chunks, key=score_chunk, reverse=True)
        return sorted_chunks