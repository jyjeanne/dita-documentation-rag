"""
Chunk re-ranker for improved retrieval quality
Re-scores retrieved chunks based on semantic relevance
"""

from typing import List, Dict, Tuple
import re
from collections import Counter
import math


class ChunkReranker:
    """Re-rank retrieved chunks by relevance"""

    def __init__(self):
        """Initialize reranker"""
        pass

    def _calculate_bm25_score(self, query: str, document: str, avg_doc_length: float = 500) -> float:
        """
        Calculate BM25 score for query-document pair

        Args:
            query: Search query
            document: Document text
            avg_doc_length: Average document length in corpus

        Returns:
            BM25 score
        """
        # BM25 parameters
        k1 = 1.5
        b = 0.75

        # Tokenize
        query_terms = query.lower().split()
        doc_terms = document.lower().split()
        doc_length = len(doc_terms)

        # Term frequencies
        doc_term_freq = Counter(doc_terms)

        score = 0.0
        for term in query_terms:
            if term in doc_term_freq:
                tf = doc_term_freq[term]
                # BM25 formula
                numerator = tf * (k1 + 1)
                denominator = tf + k1 * (1 - b + b * (doc_length / avg_doc_length))
                score += numerator / denominator

        return score

    def _calculate_semantic_overlap(self, query: str, document: str) -> float:
        """
        Calculate semantic overlap score

        Args:
            query: Search query
            document: Document text

        Returns:
            Overlap score (0-1)
        """
        query_words = set(query.lower().split())
        doc_words = set(document.lower().split())

        if not query_words:
            return 0.0

        intersection = len(query_words.intersection(doc_words))
        return intersection / len(query_words)

    def _calculate_position_score(self, chunk: Dict) -> float:
        """
        Score based on chunk position (first chunks often more important)

        Args:
            chunk: Chunk dictionary with metadata

        Returns:
            Position score (0-1)
        """
        chunk_index = chunk['metadata'].get('chunk_index', 0)
        total_chunks = chunk['metadata'].get('total_chunks', 1)

        if total_chunks == 1:
            return 1.0

        # Inverse position scoring (earlier = better)
        position_ratio = 1 - (chunk_index / total_chunks)
        return 0.5 + (position_ratio * 0.5)  # Range: 0.5-1.0

    def _calculate_type_score(self, chunk: Dict, query: str) -> float:
        """
        Score based on document type relevance

        Args:
            chunk: Chunk dictionary with metadata
            query: Search query

        Returns:
            Type score (0-1)
        """
        doc_type = chunk['metadata'].get('type', 'unknown').lower()

        # Question keywords to type mapping
        type_preferences = {
            'concept': ['qu\'est-ce', 'what', 'définir', 'define', 'expliquer', 'explain'],
            'task': ['comment', 'how', 'créer', 'create', 'faire', 'do'],
            'reference': ['liste', 'list', 'attribut', 'attribute', 'élément', 'element']
        }

        query_lower = query.lower()

        # Check if query matches type
        for dtype, keywords in type_preferences.items():
            if doc_type == dtype:
                if any(kw in query_lower for kw in keywords):
                    return 1.0
                else:
                    return 0.7

        return 0.8  # Default score

    def _calculate_length_score(self, document: str) -> float:
        """
        Score based on chunk length (not too short, not too long)

        Args:
            document: Document text

        Returns:
            Length score (0-1)
        """
        length = len(document)

        # Optimal length range: 200-800 characters
        if 200 <= length <= 800:
            return 1.0
        elif length < 200:
            return length / 200  # Penalize very short
        else:
            # Penalize very long
            return max(0.5, 1.0 - ((length - 800) / 2000))

    def rerank(
        self,
        query: str,
        chunks: List[Dict],
        top_k: int = None,
        weights: Dict[str, float] = None
    ) -> List[Tuple[Dict, float]]:
        """
        Re-rank chunks by relevance

        Args:
            query: Search query
            chunks: List of retrieved chunks
            top_k: Number of top results to return (None = all)
            weights: Custom weights for scoring components

        Returns:
            List of (chunk, score) tuples, sorted by score descending
        """
        if not chunks:
            return []

        # Default weights
        if weights is None:
            weights = {
                'bm25': 0.35,
                'semantic': 0.25,
                'position': 0.15,
                'type': 0.15,
                'length': 0.10
            }

        scored_chunks = []

        for chunk in chunks:
            document = chunk.get('content', '')

            # Calculate component scores
            bm25_score = self._calculate_bm25_score(query, document)
            semantic_score = self._calculate_semantic_overlap(query, document)
            position_score = self._calculate_position_score(chunk)
            type_score = self._calculate_type_score(chunk, query)
            length_score = self._calculate_length_score(document)

            # Normalize BM25 score (heuristic)
            bm25_normalized = min(1.0, bm25_score / 10.0)

            # Weighted final score
            final_score = (
                weights['bm25'] * bm25_normalized +
                weights['semantic'] * semantic_score +
                weights['position'] * position_score +
                weights['type'] * type_score +
                weights['length'] * length_score
            )

            scored_chunks.append((chunk, final_score))

        # Sort by score descending
        scored_chunks.sort(key=lambda x: x[1], reverse=True)

        # Return top_k if specified
        if top_k:
            return scored_chunks[:top_k]

        return scored_chunks

    def rerank_sources(self, query: str, sources: List[Dict], top_k: int = 4) -> List[Dict]:
        """
        Simplified rerank for sources (returns just the chunks)

        Args:
            query: Search query
            sources: List of source chunks
            top_k: Number of results to return

        Returns:
            Reranked list of chunks
        """
        reranked = self.rerank(query, sources, top_k=top_k)
        return [chunk for chunk, score in reranked]


# Singleton instance
_reranker_instance = None


def get_reranker() -> ChunkReranker:
    """Get global reranker instance"""
    global _reranker_instance
    if _reranker_instance is None:
        _reranker_instance = ChunkReranker()
    return _reranker_instance
