"""
Factory module for creating RAG system instances
Consolidates initialization logic and provides dependency injection
"""

from typing import Optional
from pathlib import Path

from config import Config
from logger import RAGLogger
from reranker import ChunkReranker


def create_rag_system(
    logger: Optional[RAGLogger] = None,
    reranker: Optional[ChunkReranker] = None,
    validate_config: bool = True
):
    """
    Create a configured RAG system instance with dependency injection

    Args:
        logger: Optional logger instance (creates new if None)
        reranker: Optional reranker instance (creates new if None)
        validate_config: Whether to validate configuration before creating

    Returns:
        Configured DITARAGSystem instance

    Raises:
        ValueError: If configuration validation fails
        FileNotFoundError: If required files are missing
    """
    # Import here to avoid circular imports
    from rag_system import DITARAGSystem

    # Validate configuration if requested
    if validate_config:
        Config.validate()

    # Create dependencies if not provided
    if logger is None:
        logger = RAGLogger(log_dir=str(Config.LOG_DIR))

    if reranker is None and Config.USE_RERANKING:
        reranker = ChunkReranker(weights=Config.get_rerank_weights())

    # Create and return RAG system
    return DITARAGSystem(
        model_path=str(Config.LLM_MODEL_PATH),
        chroma_db_path=str(Config.CHROMA_DB_PATH),
        embedding_model=Config.EMBEDDING_MODEL,
        n_ctx=Config.N_CTX,
        n_gpu_layers=Config.N_GPU_LAYERS,
        temperature=Config.TEMPERATURE,
        max_tokens=Config.MAX_TOKENS,
        retrieval_k=Config.RETRIEVAL_K,
        prompt_mode=Config.DEFAULT_PROMPT_MODE,
        use_reranker=Config.USE_RERANKING,
        logger=logger,
        reranker=reranker
    )


def create_index_builder(validate_config: bool = True):
    """
    Create a configured index builder instance

    Args:
        validate_config: Whether to validate configuration before creating

    Returns:
        Configured RAGIndexBuilder instance
    """
    from index_builder import RAGIndexBuilder

    if validate_config:
        # Don't validate LLM path for index builder
        pass

    return RAGIndexBuilder(
        persist_directory=Config.CHROMA_DB_PATH,
        collection_name=Config.COLLECTION_NAME,
        embedding_model=Config.EMBEDDING_MODEL
    )


def create_deduplicator():
    """
    Create a configured deduplicator instance

    Returns:
        Configured DITADeduplicator instance
    """
    from deduplicator import DITADeduplicator

    return DITADeduplicator(
        similarity_threshold=Config.DEDUP_SIMILARITY_THRESHOLD,
        min_length=Config.DEDUP_MIN_LENGTH
    )
