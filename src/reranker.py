"""
Chunk re-ranker for improved retrieval quality
Re-scores retrieved chunks based on semantic relevance
"""

from typing import List, Dict, Tuple, Optional, Any
from collections import Counter


class ChunkReranker:
    """Re-rank retrieved chunks by relevance using multiple scoring criteria"""

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        """
        Initialize reranker with scoring weights

        Args:
            weights: Dictionary of scoring weights (must sum to 1.0)
                    Keys: 'bm25', 'semantic', 'position', 'type', 'length'
        """
        if weights is None:
            self.weights = {
                'bm25': 0.35,
                'semantic': 0.25,
                'position': 0.15,
                'type': 0.15,
                'length': 0.10
            }
        else:
            self.weights = weights

        # Validate weights sum to 1.0
        total = sum(self.weights.values())
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"Weights must sum to 1.0, got {total:.3f}")

    def _calculate_bm25_score(
        self,
        query: str,
        document: str,
        avg_doc_length: float = 500.0
    ) -> float:
        """
        Calculate BM25 score for query-document pair

        Args:
            query: Search query
            document: Document text
            avg_doc_length: Average document length in corpus

        Returns:
            BM25 score (unnormalized)
        """
        # BM25 parameters
        k1 = 1.5
        b = 0.75

        # Tokenize
        query_terms = query.lower().split()
        doc_terms = document.lower().split()
        doc_length = len(doc_terms)

        if doc_length == 0:
            return 0.0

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
        Calculate semantic overlap score based on word intersection

        Args:
            query: Search query
            document: Document text

        Returns:
            Overlap score (0.0-1.0)
        """
        query_words = set(query.lower().split())
        doc_words = set(document.lower().split())

        if not query_words:
            return 0.0

        intersection = len(query_words.intersection(doc_words))
        return intersection / len(query_words)

    def _calculate_position_score(self, chunk: Dict[str, Any]) -> float:
        """
        Score based on chunk position (first chunks often more important)

        Args:
            chunk: Chunk dictionary with metadata

        Returns:
            Position score (0.5-1.0)
        """
        metadata = chunk.get('metadata', {})
        chunk_index = metadata.get('chunk_index', 0)
        total_chunks = metadata.get('total_chunks', 1)

        if total_chunks <= 1:
            return 1.0

        # Inverse position scoring (earlier = better)
        position_ratio = 1 - (chunk_index / total_chunks)
        return 0.5 + (position_ratio * 0.5)  # Range: 0.5-1.0

    def _calculate_type_score(self, chunk: Dict[str, Any], query: str) -> float:
        """
        Score based on document type relevance to query

        Args:
            chunk: Chunk dictionary with metadata
            query: Search query

        Returns:
            Type score (0.7-1.0)
        """
        metadata = chunk.get('metadata', {})
        doc_type = metadata.get('type', 'unknown').lower()

        # Question keywords to type mapping
        type_preferences: Dict[str, List[str]] = {
            'concept': ['qu\'est-ce', 'what', 'définir', 'define', 'expliquer', 'explain'],
            'task': ['comment', 'how', 'créer', 'create', 'faire', 'do', 'étapes', 'steps'],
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
        Score based on chunk length (optimal range preferred)

        Args:
            document: Document text

        Returns:
            Length score (0.0-1.0)
        """
        length = len(document)

        # Optimal length range: 200-800 characters
        if 200 <= length <= 800:
            return 1.0
        elif length < 200:
            return max(0.1, length / 200)  # Penalize very short
        else:
            # Penalize very long (gradual decay)
            return max(0.5, 1.0 - ((length - 800) / 2000))

    def rerank(
        self,
        query: str,
        chunks: List[Dict[str, Any]],
        top_k: Optional[int] = None,
        weights: Optional[Dict[str, float]] = None
    ) -> List[Tuple[Dict[str, Any], float]]:
        """
        Re-rank chunks by relevance using weighted scoring

        Args:
            query: Search query
            chunks: List of retrieved chunks with 'content' and 'metadata' keys
            top_k: Number of top results to return (None = all)
            weights: Custom weights override (uses instance weights if None)

        Returns:
            List of (chunk, score) tuples, sorted by score descending
        """
        if not chunks:
            return []

        # Use instance weights if not overridden
        scoring_weights = weights if weights is not None else self.weights

        scored_chunks: List[Tuple[Dict[str, Any], float]] = []

        for chunk in chunks:
            document = chunk.get('content', '')

            # Calculate component scores
            bm25_score = self._calculate_bm25_score(query, document)
            semantic_score = self._calculate_semantic_overlap(query, document)
            position_score = self._calculate_position_score(chunk)
            type_score = self._calculate_type_score(chunk, query)
            length_score = self._calculate_length_score(document)

            # Normalize BM25 score (heuristic normalization)
            bm25_normalized = min(1.0, bm25_score / 10.0)

            # Weighted final score
            final_score = (
                scoring_weights.get('bm25', 0.35) * bm25_normalized +
                scoring_weights.get('semantic', 0.25) * semantic_score +
                scoring_weights.get('position', 0.15) * position_score +
                scoring_weights.get('type', 0.15) * type_score +
                scoring_weights.get('length', 0.10) * length_score
            )

            scored_chunks.append((chunk, final_score))

        # Sort by score descending
        scored_chunks.sort(key=lambda x: x[1], reverse=True)

        # Return top_k if specified
        if top_k is not None and top_k > 0:
            return scored_chunks[:top_k]

        return scored_chunks

    def rerank_sources(
        self,
        query: str,
        sources: List[Dict[str, Any]],
        top_k: int = 4
    ) -> List[Dict[str, Any]]:
        """
        Simplified rerank for sources (returns just the chunks)

        Args:
            query: Search query
            sources: List of source chunks
            top_k: Number of results to return

        Returns:
            Reranked list of chunks without scores
        """
        reranked = self.rerank(query, sources, top_k=top_k)
        return [chunk for chunk, score in reranked]

    def get_detailed_scores(
        self,
        query: str,
        chunk: Dict[str, Any]
    ) -> Dict[str, float]:
        """
        Get detailed breakdown of scores for a single chunk

        Args:
            query: Search query
            chunk: Chunk dictionary

        Returns:
            Dictionary with individual score components
        """
        document = chunk.get('content', '')

        bm25_raw = self._calculate_bm25_score(query, document)
        return {
            'bm25_raw': bm25_raw,
            'bm25_normalized': min(1.0, bm25_raw / 10.0),
            'semantic_overlap': self._calculate_semantic_overlap(query, document),
            'position': self._calculate_position_score(chunk),
            'type_relevance': self._calculate_type_score(chunk, query),
            'length': self._calculate_length_score(document)
        }
