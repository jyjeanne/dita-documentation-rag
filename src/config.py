"""Configuration management for DITA RAG System"""

import os
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Suppress ChromaDB telemetry (centralized here to avoid duplication)
os.environ['ANONYMIZED_TELEMETRY'] = 'False'
os.environ['CHROMA_TELEMETRY'] = 'False'


class Config:
    """Configuration class for RAG system with centralized settings"""

    # ==========================================================================
    # PATHS
    # ==========================================================================
    DITA_OT_HOME: str = os.getenv("DITA_OT_HOME", "/opt/dita-ot-4.1.2")
    DITA_SOURCE_DIR: Path = Path(os.getenv("DITA_SOURCE_DIR", "./data/source_dita"))
    OUTPUT_DIR: Path = Path(os.getenv("OUTPUT_DIR", "./output"))
    CHROMA_DB_PATH: Path = Path(os.getenv("CHROMA_DB_PATH", "./data/chroma_db"))
    LOG_DIR: Path = Path(os.getenv("LOG_DIR", "./logs"))

    # ==========================================================================
    # LLM MODEL
    # ==========================================================================
    LLM_MODEL_PATH: Path = Path(os.getenv(
        "LLM_MODEL_PATH",
        "./models/Phi-3-mini-4k-instruct-q4.gguf"
    ))
    EMBEDDING_MODEL: str = os.getenv(
        "EMBEDDING_MODEL",
        "sentence-transformers/all-MiniLM-L6-v2"
    )

    # ==========================================================================
    # LLM INFERENCE
    # ==========================================================================
    N_CTX: int = int(os.getenv("N_CTX", "2048"))
    N_GPU_LAYERS: int = int(os.getenv("N_GPU_LAYERS", "0"))
    TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.1"))
    MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "200"))
    N_THREADS: int = int(os.getenv("N_THREADS", "0"))
    TOP_P: float = float(os.getenv("TOP_P", "0.95"))
    REPEAT_PENALTY: float = float(os.getenv("REPEAT_PENALTY", "1.1"))

    # ==========================================================================
    # RAG RETRIEVAL
    # ==========================================================================
    RETRIEVAL_K: int = int(os.getenv("RETRIEVAL_K", "4"))
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "1000"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "200"))
    COLLECTION_NAME: str = os.getenv("COLLECTION_NAME", "dita_docs")

    # ==========================================================================
    # DEDUPLICATION
    # ==========================================================================
    DEDUP_MIN_LENGTH: int = int(os.getenv("DEDUP_MIN_LENGTH", "50"))
    DEDUP_SIMILARITY_THRESHOLD: float = float(os.getenv("DEDUP_SIMILARITY_THRESHOLD", "0.85"))

    # ==========================================================================
    # RE-RANKING WEIGHTS (must sum to 1.0)
    # ==========================================================================
    RERANK_BM25_WEIGHT: float = float(os.getenv("RERANK_BM25_WEIGHT", "0.35"))
    RERANK_SEMANTIC_WEIGHT: float = float(os.getenv("RERANK_SEMANTIC_WEIGHT", "0.25"))
    RERANK_POSITION_WEIGHT: float = float(os.getenv("RERANK_POSITION_WEIGHT", "0.15"))
    RERANK_TYPE_WEIGHT: float = float(os.getenv("RERANK_TYPE_WEIGHT", "0.15"))
    RERANK_LENGTH_WEIGHT: float = float(os.getenv("RERANK_LENGTH_WEIGHT", "0.10"))

    @classmethod
    def get_rerank_weights(cls) -> Dict[str, float]:
        """Get re-ranking weights as dictionary"""
        return {
            'bm25': cls.RERANK_BM25_WEIGHT,
            'semantic': cls.RERANK_SEMANTIC_WEIGHT,
            'position': cls.RERANK_POSITION_WEIGHT,
            'type': cls.RERANK_TYPE_WEIGHT,
            'length': cls.RERANK_LENGTH_WEIGHT
        }

    # ==========================================================================
    # LOGGING
    # ==========================================================================
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_JSON_ENABLED: bool = os.getenv("LOG_JSON_ENABLED", "true").lower() == "true"
    LOG_MAX_SIZE_MB: int = int(os.getenv("LOG_MAX_SIZE_MB", "10"))
    LOG_BACKUP_COUNT: int = int(os.getenv("LOG_BACKUP_COUNT", "5"))

    # ==========================================================================
    # PROMPT SETTINGS
    # ==========================================================================
    DEFAULT_PROMPT_MODE: str = os.getenv("DEFAULT_PROMPT_MODE", "default")
    USE_RERANKING: bool = os.getenv("USE_RERANKING", "true").lower() == "true"
    SHOW_SOURCES: bool = os.getenv("SHOW_SOURCES", "true").lower() == "true"
    MAX_QUERY_HISTORY: int = int(os.getenv("MAX_QUERY_HISTORY", "10"))

    # ==========================================================================
    # RETRY SETTINGS
    # ==========================================================================
    RETRY_MAX_ATTEMPTS: int = int(os.getenv("RETRY_MAX_ATTEMPTS", "3"))
    RETRY_MIN_WAIT: int = int(os.getenv("RETRY_MIN_WAIT", "1"))
    RETRY_MAX_WAIT: int = int(os.getenv("RETRY_MAX_WAIT", "10"))

    # ==========================================================================
    # CACHE SETTINGS
    # ==========================================================================
    CACHE_ENABLED: bool = os.getenv("CACHE_ENABLED", "true").lower() == "true"
    CACHE_MAX_SIZE: int = int(os.getenv("CACHE_MAX_SIZE", "100"))
    CACHE_TTL_SECONDS: int = int(os.getenv("CACHE_TTL_SECONDS", "3600"))

    @classmethod
    def validate(cls) -> bool:
        """
        Validate configuration settings

        Returns:
            True if valid

        Raises:
            ValueError: If configuration is invalid
        """
        errors = []

        # Validate paths
        if not cls.LLM_MODEL_PATH.exists():
            errors.append(f"LLM model not found at: {cls.LLM_MODEL_PATH}")

        # Validate numeric ranges
        if cls.N_CTX <= 0:
            errors.append(f"N_CTX must be positive, got: {cls.N_CTX}")

        if not 0.0 <= cls.TEMPERATURE <= 2.0:
            errors.append(f"TEMPERATURE must be between 0.0 and 2.0, got: {cls.TEMPERATURE}")

        if cls.RETRIEVAL_K <= 0:
            errors.append(f"RETRIEVAL_K must be positive, got: {cls.RETRIEVAL_K}")

        if cls.CHUNK_SIZE <= 0:
            errors.append(f"CHUNK_SIZE must be positive, got: {cls.CHUNK_SIZE}")

        if cls.CHUNK_OVERLAP < 0:
            errors.append(f"CHUNK_OVERLAP must be non-negative, got: {cls.CHUNK_OVERLAP}")

        if cls.CHUNK_OVERLAP >= cls.CHUNK_SIZE:
            errors.append(f"CHUNK_OVERLAP must be less than CHUNK_SIZE")

        # Validate re-ranking weights sum to 1.0
        weights_sum = (
            cls.RERANK_BM25_WEIGHT +
            cls.RERANK_SEMANTIC_WEIGHT +
            cls.RERANK_POSITION_WEIGHT +
            cls.RERANK_TYPE_WEIGHT +
            cls.RERANK_LENGTH_WEIGHT
        )
        if abs(weights_sum - 1.0) > 0.01:  # Allow small floating point error
            errors.append(f"Re-ranking weights must sum to 1.0, got: {weights_sum:.3f}")

        # Validate deduplication threshold
        if not 0.0 <= cls.DEDUP_SIMILARITY_THRESHOLD <= 1.0:
            errors.append(
                f"DEDUP_SIMILARITY_THRESHOLD must be between 0.0 and 1.0, "
                f"got: {cls.DEDUP_SIMILARITY_THRESHOLD}"
            )

        if errors:
            raise ValueError("Configuration errors:\n" + "\n".join(f"  - {e}" for e in errors))

        return True

    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """
        Export configuration as dictionary

        Returns:
            Dictionary of all configuration values
        """
        return {
            'paths': {
                'dita_ot_home': str(cls.DITA_OT_HOME),
                'dita_source_dir': str(cls.DITA_SOURCE_DIR),
                'output_dir': str(cls.OUTPUT_DIR),
                'chroma_db_path': str(cls.CHROMA_DB_PATH),
                'log_dir': str(cls.LOG_DIR),
                'llm_model_path': str(cls.LLM_MODEL_PATH),
            },
            'llm': {
                'embedding_model': cls.EMBEDDING_MODEL,
                'n_ctx': cls.N_CTX,
                'n_gpu_layers': cls.N_GPU_LAYERS,
                'temperature': cls.TEMPERATURE,
                'max_tokens': cls.MAX_TOKENS,
                'top_p': cls.TOP_P,
                'repeat_penalty': cls.REPEAT_PENALTY,
            },
            'rag': {
                'retrieval_k': cls.RETRIEVAL_K,
                'chunk_size': cls.CHUNK_SIZE,
                'chunk_overlap': cls.CHUNK_OVERLAP,
                'collection_name': cls.COLLECTION_NAME,
            },
            'deduplication': {
                'min_length': cls.DEDUP_MIN_LENGTH,
                'similarity_threshold': cls.DEDUP_SIMILARITY_THRESHOLD,
            },
            'reranking': cls.get_rerank_weights(),
            'cache': {
                'enabled': cls.CACHE_ENABLED,
                'max_size': cls.CACHE_MAX_SIZE,
                'ttl_seconds': cls.CACHE_TTL_SECONDS,
            },
        }

    @classmethod
    def print_config(cls) -> None:
        """Print current configuration to console"""
        import json
        print("\n" + "=" * 80)
        print("DITA RAG System Configuration")
        print("=" * 80)
        print(json.dumps(cls.to_dict(), indent=2))
        print("=" * 80 + "\n")
