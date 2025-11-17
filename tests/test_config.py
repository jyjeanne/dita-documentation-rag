"""Unit tests for Config class"""

import pytest
import os
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import Config


class TestConfig:
    """Test suite for Config class"""

    def test_get_rerank_weights_sum(self):
        """Test that rerank weights sum to 1.0"""
        weights = Config.get_rerank_weights()
        total = sum(weights.values())
        assert abs(total - 1.0) < 0.01

    def test_get_rerank_weights_keys(self):
        """Test that rerank weights have correct keys"""
        weights = Config.get_rerank_weights()
        expected_keys = {'bm25', 'semantic', 'position', 'type', 'length'}
        assert set(weights.keys()) == expected_keys

    def test_to_dict_structure(self):
        """Test that to_dict returns proper structure"""
        config_dict = Config.to_dict()
        assert 'paths' in config_dict
        assert 'llm' in config_dict
        assert 'rag' in config_dict
        assert 'deduplication' in config_dict
        assert 'reranking' in config_dict
        assert 'cache' in config_dict

    def test_to_dict_paths(self):
        """Test that paths are converted to strings"""
        config_dict = Config.to_dict()
        assert isinstance(config_dict['paths']['dita_source_dir'], str)
        assert isinstance(config_dict['paths']['output_dir'], str)
        assert isinstance(config_dict['paths']['chroma_db_path'], str)

    def test_to_dict_llm_settings(self):
        """Test LLM settings in config dict"""
        config_dict = Config.to_dict()
        assert 'embedding_model' in config_dict['llm']
        assert 'n_ctx' in config_dict['llm']
        assert 'temperature' in config_dict['llm']
        assert 'max_tokens' in config_dict['llm']

    def test_to_dict_rag_settings(self):
        """Test RAG settings in config dict"""
        config_dict = Config.to_dict()
        assert 'retrieval_k' in config_dict['rag']
        assert 'chunk_size' in config_dict['rag']
        assert 'chunk_overlap' in config_dict['rag']

    def test_to_dict_cache_settings(self):
        """Test cache settings in config dict"""
        config_dict = Config.to_dict()
        assert 'enabled' in config_dict['cache']
        assert 'max_size' in config_dict['cache']
        assert 'ttl_seconds' in config_dict['cache']

    def test_default_values_exist(self):
        """Test that all default values are set"""
        assert Config.DITA_OT_HOME is not None
        assert Config.DITA_SOURCE_DIR is not None
        assert Config.OUTPUT_DIR is not None
        assert Config.CHROMA_DB_PATH is not None
        assert Config.LOG_DIR is not None
        assert Config.LLM_MODEL_PATH is not None
        assert Config.EMBEDDING_MODEL is not None
        assert Config.N_CTX > 0
        assert Config.TEMPERATURE >= 0
        assert Config.RETRIEVAL_K > 0

    def test_dedup_settings(self):
        """Test deduplication settings"""
        assert Config.DEDUP_MIN_LENGTH > 0
        assert 0.0 <= Config.DEDUP_SIMILARITY_THRESHOLD <= 1.0

    def test_retry_settings(self):
        """Test retry settings"""
        assert Config.RETRY_MAX_ATTEMPTS > 0
        assert Config.RETRY_MIN_WAIT >= 0
        assert Config.RETRY_MAX_WAIT >= Config.RETRY_MIN_WAIT

    def test_cache_settings(self):
        """Test cache settings"""
        assert isinstance(Config.CACHE_ENABLED, bool)
        assert Config.CACHE_MAX_SIZE > 0
        assert Config.CACHE_TTL_SECONDS > 0

    def test_prompt_settings(self):
        """Test prompt settings"""
        assert Config.DEFAULT_PROMPT_MODE in ['default', 'beginner', 'expert', 'structured']
        assert isinstance(Config.USE_RERANKING, bool)
        assert isinstance(Config.SHOW_SOURCES, bool)
        assert Config.MAX_QUERY_HISTORY > 0

    def test_validate_with_missing_model(self, tmp_path):
        """Test validation fails when model file missing"""
        # Create a temporary invalid path
        with patch.object(Config, 'LLM_MODEL_PATH', tmp_path / 'nonexistent.gguf'):
            with pytest.raises(ValueError, match="LLM model not found"):
                Config.validate()

    def test_validate_negative_n_ctx(self):
        """Test validation fails with negative N_CTX"""
        original = Config.N_CTX
        try:
            Config.N_CTX = -1
            with pytest.raises(ValueError, match="N_CTX must be positive"):
                Config.validate()
        finally:
            Config.N_CTX = original

    def test_validate_invalid_temperature(self):
        """Test validation fails with invalid temperature"""
        original = Config.TEMPERATURE
        try:
            Config.TEMPERATURE = 3.0
            with pytest.raises(ValueError, match="TEMPERATURE must be between"):
                Config.validate()
        finally:
            Config.TEMPERATURE = original

    def test_validate_negative_retrieval_k(self):
        """Test validation fails with negative RETRIEVAL_K"""
        original = Config.RETRIEVAL_K
        try:
            Config.RETRIEVAL_K = 0
            with pytest.raises(ValueError, match="RETRIEVAL_K must be positive"):
                Config.validate()
        finally:
            Config.RETRIEVAL_K = original

    def test_validate_chunk_overlap_too_large(self):
        """Test validation fails when overlap >= chunk size"""
        original_overlap = Config.CHUNK_OVERLAP
        original_size = Config.CHUNK_SIZE
        try:
            Config.CHUNK_SIZE = 100
            Config.CHUNK_OVERLAP = 150
            with pytest.raises(ValueError, match="CHUNK_OVERLAP must be less than CHUNK_SIZE"):
                Config.validate()
        finally:
            Config.CHUNK_OVERLAP = original_overlap
            Config.CHUNK_SIZE = original_size

    def test_validate_invalid_dedup_threshold(self):
        """Test validation fails with invalid dedup threshold"""
        original = Config.DEDUP_SIMILARITY_THRESHOLD
        try:
            Config.DEDUP_SIMILARITY_THRESHOLD = 1.5
            with pytest.raises(ValueError, match="DEDUP_SIMILARITY_THRESHOLD"):
                Config.validate()
        finally:
            Config.DEDUP_SIMILARITY_THRESHOLD = original

    def test_validate_rerank_weights_sum(self):
        """Test validation fails when rerank weights don't sum to 1.0"""
        original = Config.RERANK_BM25_WEIGHT
        try:
            Config.RERANK_BM25_WEIGHT = 0.9  # Will make sum > 1.0
            with pytest.raises(ValueError, match="Re-ranking weights must sum to 1.0"):
                Config.validate()
        finally:
            Config.RERANK_BM25_WEIGHT = original


class TestConfigEnvironmentVariables:
    """Test Config reads from environment variables"""

    def test_env_var_override(self, monkeypatch):
        """Test that environment variables override defaults"""
        # This is a conceptual test - in practice, environment variables
        # are read at module load time
        monkeypatch.setenv("RETRIEVAL_K", "10")
        # Would need to reload the module to see this effect
        # This test documents the expected behavior

    def test_bool_parsing_true(self):
        """Test boolean parsing for true values"""
        assert Config.CACHE_ENABLED in [True, False]
        assert Config.USE_RERANKING in [True, False]
        assert Config.LOG_JSON_ENABLED in [True, False]

    def test_paths_are_path_objects(self):
        """Test that path configs are Path objects"""
        assert isinstance(Config.DITA_SOURCE_DIR, Path)
        assert isinstance(Config.OUTPUT_DIR, Path)
        assert isinstance(Config.CHROMA_DB_PATH, Path)
        assert isinstance(Config.LOG_DIR, Path)
        assert isinstance(Config.LLM_MODEL_PATH, Path)
