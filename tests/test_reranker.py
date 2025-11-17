"""Unit tests for ChunkReranker"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from reranker import ChunkReranker


class TestChunkReranker:
    """Test suite for ChunkReranker"""

    def test_init_default_weights(self):
        """Test initialization with default weights"""
        reranker = ChunkReranker()
        assert reranker.weights['bm25'] == 0.35
        assert reranker.weights['semantic'] == 0.25
        assert reranker.weights['position'] == 0.15
        assert reranker.weights['type'] == 0.15
        assert reranker.weights['length'] == 0.10
        assert abs(sum(reranker.weights.values()) - 1.0) < 0.01

    def test_init_custom_weights(self):
        """Test initialization with custom weights"""
        custom_weights = {
            'bm25': 0.5,
            'semantic': 0.2,
            'position': 0.1,
            'type': 0.1,
            'length': 0.1
        }
        reranker = ChunkReranker(weights=custom_weights)
        assert reranker.weights == custom_weights

    def test_init_invalid_weights_sum(self):
        """Test that invalid weights raise error"""
        invalid_weights = {
            'bm25': 0.5,
            'semantic': 0.5,
            'position': 0.1,
            'type': 0.1,
            'length': 0.1
        }
        with pytest.raises(ValueError, match="must sum to 1.0"):
            ChunkReranker(weights=invalid_weights)

    def test_calculate_bm25_score_basic(self):
        """Test BM25 score calculation"""
        reranker = ChunkReranker()
        query = "create file"
        document = "To create a file, use the new file command"
        score = reranker._calculate_bm25_score(query, document)
        assert score > 0
        assert isinstance(score, float)

    def test_calculate_bm25_score_no_match(self):
        """Test BM25 score with no matching terms"""
        reranker = ChunkReranker()
        query = "apple orange"
        document = "banana grape pear"
        score = reranker._calculate_bm25_score(query, document)
        assert score == 0.0

    def test_calculate_bm25_score_empty_document(self):
        """Test BM25 score with empty document"""
        reranker = ChunkReranker()
        query = "test query"
        document = ""
        score = reranker._calculate_bm25_score(query, document)
        assert score == 0.0

    def test_calculate_semantic_overlap(self):
        """Test semantic overlap calculation"""
        reranker = ChunkReranker()
        query = "create new file"
        document = "To create a new file in the system"
        score = reranker._calculate_semantic_overlap(query, document)
        assert 0.0 <= score <= 1.0
        assert score > 0.5  # Should have high overlap

    def test_calculate_semantic_overlap_no_match(self):
        """Test semantic overlap with no matching words"""
        reranker = ChunkReranker()
        query = "apple orange"
        document = "banana grape pear"
        score = reranker._calculate_semantic_overlap(query, document)
        assert score == 0.0

    def test_calculate_semantic_overlap_empty_query(self):
        """Test semantic overlap with empty query"""
        reranker = ChunkReranker()
        query = ""
        document = "some text here"
        score = reranker._calculate_semantic_overlap(query, document)
        assert score == 0.0

    def test_calculate_position_score_first_chunk(self):
        """Test position score for first chunk"""
        reranker = ChunkReranker()
        chunk = {
            'content': 'test',
            'metadata': {'chunk_index': 0, 'total_chunks': 10}
        }
        score = reranker._calculate_position_score(chunk)
        assert score == 1.0  # First chunk gets highest score

    def test_calculate_position_score_last_chunk(self):
        """Test position score for last chunk"""
        reranker = ChunkReranker()
        chunk = {
            'content': 'test',
            'metadata': {'chunk_index': 9, 'total_chunks': 10}
        }
        score = reranker._calculate_position_score(chunk)
        assert score == 0.55  # Last chunk gets lowest score

    def test_calculate_position_score_single_chunk(self):
        """Test position score for single chunk document"""
        reranker = ChunkReranker()
        chunk = {
            'content': 'test',
            'metadata': {'chunk_index': 0, 'total_chunks': 1}
        }
        score = reranker._calculate_position_score(chunk)
        assert score == 1.0

    def test_calculate_type_score_matching_task(self):
        """Test type score when query matches task type"""
        reranker = ChunkReranker()
        chunk = {
            'content': 'test',
            'metadata': {'type': 'task'}
        }
        query = "comment créer un fichier"  # "how to create a file" in French
        score = reranker._calculate_type_score(chunk, query)
        assert score == 1.0

    def test_calculate_type_score_non_matching(self):
        """Test type score when query doesn't match type"""
        reranker = ChunkReranker()
        chunk = {
            'content': 'test',
            'metadata': {'type': 'concept'}
        }
        query = "comment créer un fichier"  # Task question, concept doc
        score = reranker._calculate_type_score(chunk, query)
        assert score == 0.7  # Non-matching type

    def test_calculate_length_score_optimal(self):
        """Test length score for optimal length"""
        reranker = ChunkReranker()
        document = "a" * 500  # Within optimal range
        score = reranker._calculate_length_score(document)
        assert score == 1.0

    def test_calculate_length_score_too_short(self):
        """Test length score for too short document"""
        reranker = ChunkReranker()
        document = "a" * 100  # Too short
        score = reranker._calculate_length_score(document)
        assert 0.0 < score < 1.0
        assert score == 0.5  # 100/200

    def test_calculate_length_score_too_long(self):
        """Test length score for too long document"""
        reranker = ChunkReranker()
        document = "a" * 2000  # Too long
        score = reranker._calculate_length_score(document)
        assert 0.5 <= score < 1.0

    def test_rerank_empty_chunks(self):
        """Test reranking with empty chunks list"""
        reranker = ChunkReranker()
        result = reranker.rerank("test query", [])
        assert result == []

    def test_rerank_single_chunk(self):
        """Test reranking with single chunk"""
        reranker = ChunkReranker()
        chunks = [{
            'content': 'This is test content about creating files',
            'metadata': {'chunk_index': 0, 'total_chunks': 1, 'type': 'task'}
        }]
        result = reranker.rerank("create file", chunks)
        assert len(result) == 1
        assert isinstance(result[0], tuple)
        assert result[0][0] == chunks[0]
        assert 0.0 <= result[0][1] <= 1.0

    def test_rerank_multiple_chunks_sorting(self):
        """Test that reranking sorts chunks by score"""
        reranker = ChunkReranker()
        chunks = [
            {
                'content': 'Unrelated content about weather',
                'metadata': {'chunk_index': 5, 'total_chunks': 10, 'type': 'reference'}
            },
            {
                'content': 'How to create a new file in the system',
                'metadata': {'chunk_index': 0, 'total_chunks': 10, 'type': 'task'}
            },
            {
                'content': 'File creation is important',
                'metadata': {'chunk_index': 2, 'total_chunks': 10, 'type': 'concept'}
            }
        ]
        result = reranker.rerank("create file", chunks)

        assert len(result) == 3
        # Best match should be first (contains exact terms and is task type)
        assert result[0][0]['content'] == 'How to create a new file in the system'
        # Scores should be descending
        assert result[0][1] >= result[1][1] >= result[2][1]

    def test_rerank_with_top_k(self):
        """Test reranking with top_k limit"""
        reranker = ChunkReranker()
        chunks = [
            {'content': f'Content {i}', 'metadata': {'chunk_index': i, 'total_chunks': 5, 'type': 'concept'}}
            for i in range(5)
        ]
        result = reranker.rerank("test", chunks, top_k=2)
        assert len(result) == 2

    def test_rerank_sources_returns_chunks_only(self):
        """Test rerank_sources returns just chunks without scores"""
        reranker = ChunkReranker()
        chunks = [
            {
                'content': 'Test content one',
                'metadata': {'chunk_index': 0, 'total_chunks': 2, 'type': 'task'}
            },
            {
                'content': 'Test content two',
                'metadata': {'chunk_index': 1, 'total_chunks': 2, 'type': 'concept'}
            }
        ]
        result = reranker.rerank_sources("test", chunks, top_k=2)
        assert len(result) == 2
        assert isinstance(result[0], dict)
        assert 'content' in result[0]
        assert 'metadata' in result[0]

    def test_get_detailed_scores(self):
        """Test getting detailed score breakdown"""
        reranker = ChunkReranker()
        chunk = {
            'content': 'How to create a new file',
            'metadata': {'chunk_index': 0, 'total_chunks': 5, 'type': 'task'}
        }
        scores = reranker.get_detailed_scores("create file", chunk)

        assert 'bm25_raw' in scores
        assert 'bm25_normalized' in scores
        assert 'semantic_overlap' in scores
        assert 'position' in scores
        assert 'type_relevance' in scores
        assert 'length' in scores

        # All normalized scores should be between 0 and 1
        assert 0.0 <= scores['bm25_normalized'] <= 1.0
        assert 0.0 <= scores['semantic_overlap'] <= 1.0
        assert 0.0 <= scores['position'] <= 1.0
        assert 0.0 <= scores['type_relevance'] <= 1.0
        assert 0.0 <= scores['length'] <= 1.0
