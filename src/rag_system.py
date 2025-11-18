"""Main RAG system for querying DITA documentation"""

import warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)

# Note: ChromaDB telemetry is disabled in config.py

from pathlib import Path
from typing import Dict, List, Any, Optional
from langchain.vectorstores import Chroma
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.llms import LlamaCpp
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.callbacks.manager import CallbackManager
from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler
from langdetect import detect, LangDetectException
from datetime import datetime
import hashlib

from logger import RAGLogger
from reranker import ChunkReranker
from prompt_templates import get_prompt_by_mode


class DITARAGSystem:
    """RAG system for querying DITA documentation with dependency injection support"""

    def __init__(
        self,
        model_path: str,
        chroma_db_path: str,
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        n_ctx: int = 2048,
        n_gpu_layers: int = 0,
        temperature: float = 0.1,
        max_tokens: int = 200,
        retrieval_k: int = 4,
        prompt_mode: str = "default",
        use_reranker: bool = True,
        logger: Optional[RAGLogger] = None,
        reranker: Optional[ChunkReranker] = None,
        cache_enabled: bool = True,
        cache_max_size: int = 100
    ):
        """
        Initialize the DITA RAG system with dependency injection

        Args:
            model_path: Path to GGUF model file
            chroma_db_path: Path to ChromaDB directory
            embedding_model: Name of embedding model
            n_ctx: Context window size
            n_gpu_layers: Number of layers to offload to GPU (0 for CPU only)
            temperature: LLM temperature
            max_tokens: Maximum tokens to generate
            retrieval_k: Number of documents to retrieve
            prompt_mode: Prompt mode ('default', 'beginner', 'expert', 'structured')
            use_reranker: Enable/disable chunk re-ranking
            logger: Optional injected logger instance
            reranker: Optional injected reranker instance
            cache_enabled: Enable query result caching
            cache_max_size: Maximum cache size
        """
        self.model_path = model_path
        self.chroma_db_path = chroma_db_path
        self.embedding_model_name = embedding_model
        self.n_ctx = n_ctx
        self.n_gpu_layers = n_gpu_layers
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.retrieval_k = retrieval_k
        self.prompt_mode = prompt_mode
        self.use_reranker = use_reranker
        self.cache_enabled = cache_enabled

        # Dependency injection: use provided instances or create defaults
        self.logger = logger if logger is not None else RAGLogger()
        self.reranker = reranker if (reranker is not None and use_reranker) else (
            ChunkReranker() if use_reranker else None
        )

        # Query cache
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._cache_max_size = cache_max_size

        # Initialize components
        print("Initializing RAG system...")
        self._init_embeddings()
        self._init_vectorstore()
        self._init_llm()
        print("[SUCCESS] RAG system ready!")

        # Log system initialization
        self.logger.log_system_event('system_initialized', {
            'model': str(model_path),
            'embedding_model': embedding_model,
            'retrieval_k': retrieval_k,
            'max_tokens': max_tokens,
            'use_reranker': use_reranker,
            'cache_enabled': cache_enabled
        })

    def _init_embeddings(self) -> None:
        """Initialize embedding model"""
        print(f"Loading embedding model: {self.embedding_model_name}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=self.embedding_model_name,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )

    def _init_vectorstore(self) -> None:
        """Load vector store from disk"""
        print(f"Loading vector store from: {self.chroma_db_path}")

        if not Path(self.chroma_db_path).exists():
            raise FileNotFoundError(
                f"Vector store not found at {self.chroma_db_path}. "
                "Please run index_builder.py first."
            )

        self.vectorstore = Chroma(
            persist_directory=self.chroma_db_path,
            embedding_function=self.embeddings,
            collection_name="dita_docs"
        )

    def _init_llm(self) -> None:
        """Initialize local LLM with streaming callback"""
        print(f"Loading LLM model: {self.model_path}")

        if not Path(self.model_path).exists():
            raise FileNotFoundError(f"LLM model not found at: {self.model_path}")

        callback_manager = CallbackManager([StreamingStdOutCallbackHandler()])

        self.llm = LlamaCpp(
            model_path=str(self.model_path),
            n_ctx=self.n_ctx,
            n_gpu_layers=self.n_gpu_layers,
            callback_manager=callback_manager,
            verbose=False,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            top_p=0.95,
            repeat_penalty=1.1
        )

    def _detect_language(self, text: str) -> str:
        """
        Detect the language of the input text

        Args:
            text: Input text to analyze

        Returns:
            Language code ('fr' or 'en')
        """
        try:
            lang = detect(text)
            if lang in ['fr', 'en']:
                return lang
            return 'fr'
        except LangDetectException:
            return 'fr'

    def _create_prompt_template(self, language: str) -> PromptTemplate:
        """
        Create prompt template based on detected language and mode

        Args:
            language: Language code ('fr' or 'en')

        Returns:
            PromptTemplate configured for the specified language and mode
        """
        return get_prompt_by_mode(language, self.prompt_mode)

    def _get_cache_key(self, question: str, mode: str) -> str:
        """Generate cache key for a query"""
        content = f"{question}|{mode}"
        return hashlib.md5(content.encode()).hexdigest()

    def _check_cache(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Check if result is in cache"""
        if not self.cache_enabled:
            return None
        return self._cache.get(cache_key)

    def _store_cache(self, cache_key: str, result: Dict[str, Any]) -> None:
        """Store result in cache"""
        if not self.cache_enabled:
            return
        if len(self._cache) >= self._cache_max_size:
            first_key = next(iter(self._cache))
            del self._cache[first_key]
        self._cache[cache_key] = result

    def query(
        self,
        question: str,
        mode: Optional[str] = None,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        Query the RAG system with automatic language detection and logging

        Args:
            question: User question
            mode: Override prompt mode (uses instance default if None)
            use_cache: Whether to use cache for this query

        Returns:
            Dictionary with 'answer', 'sources', 'language', 'mode', 'response_time' keys
        """
        if not question or len(question.strip()) < 3:
            raise ValueError("Question must be at least 3 characters long")

        question = question.strip()
        if len(question) > 5000:
            raise ValueError("Question exceeds maximum length of 5000 characters")

        effective_mode = mode if mode is not None else self.prompt_mode
        cache_key = self._get_cache_key(question, effective_mode)

        if use_cache:
            cached_result = self._check_cache(cache_key)
            if cached_result is not None:
                print("[CACHE HIT] Returning cached result")
                return cached_result

        start_time = datetime.now()

        try:
            language = self._detect_language(question)
            print(f"\n[DETECTED LANGUAGE: {language.upper()}]")
            print(f"[SEARCHING] Searching documentation...\n")

            prompt = self._create_prompt_template(language)

            qa_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=self.vectorstore.as_retriever(
                    search_kwargs={"k": self.retrieval_k}
                ),
                chain_type_kwargs={"prompt": prompt},
                return_source_documents=True
            )

            result = qa_chain.invoke({"query": question})

            sources: List[Dict[str, Any]] = [
                {
                    "content": doc.page_content,
                    "metadata": doc.metadata
                }
                for doc in result["source_documents"]
            ]

            if self.use_reranker and self.reranker and sources:
                print(f"[RERANKING] Re-scoring {len(sources)} chunks...")
                sources = self.reranker.rerank_sources(question, sources, top_k=self.retrieval_k)

            display_sources: List[Dict[str, Any]] = [
                {
                    "content": src["content"][:200] + "..." if len(src["content"]) > 200 else src["content"],
                    "metadata": src["metadata"]
                }
                for src in sources
            ]

            end_time = datetime.now()
            response_time = (end_time - start_time).total_seconds()
            answer = result["result"]

            self.logger.log_query(
                question=question,
                language=language,
                num_chunks_retrieved=len(display_sources),
                response_time=response_time,
                answer_length=len(answer),
                sources=display_sources
            )

            query_result = {
                "answer": answer,
                "sources": display_sources,
                "language": language,
                "mode": effective_mode,
                "response_time": response_time
            }

            if use_cache:
                self._store_cache(cache_key, query_result)

            return query_result

        except Exception as e:
            self.logger.log_error(
                error_type=type(e).__name__,
                error_message=str(e),
                context={'question': question, 'mode': effective_mode}
            )
            raise

    def search_similar(self, query: str, k: int = 4) -> List[Dict[str, Any]]:
        """Search for similar documents without LLM generation"""
        if not query or len(query.strip()) < 3:
            raise ValueError("Query must be at least 3 characters long")

        docs = self.vectorstore.similarity_search(query, k=k)
        return [
            {"content": doc.page_content, "metadata": doc.metadata}
            for doc in docs
        ]

    def clear_cache(self) -> None:
        """Clear the query cache"""
        self._cache.clear()
        print(f"[CACHE] Cache cleared")

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            "size": len(self._cache),
            "max_size": self._cache_max_size,
            "enabled": self.cache_enabled
        }


def main() -> None:
    """Main entry point for RAG system"""
    from config import Config

    try:
        Config.validate()
    except ValueError as e:
        print(f"Configuration error: {e}")
        return

    rag = DITARAGSystem(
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
        cache_enabled=Config.CACHE_ENABLED,
        cache_max_size=Config.CACHE_MAX_SIZE
    )

    print("\n" + "=" * 80)
    print("DITA RAG System - Ready to answer questions!")
    print("Type 'exit' or 'quit' to stop")
    print("=" * 80 + "\n")

    while True:
        question = input("\nYour question: ").strip()

        if question.lower() in ['exit', 'quit', 'q']:
            print("Goodbye!")
            break

        if not question:
            continue

        try:
            result = rag.query(question)

            print("\n" + "=" * 80)
            print("SOURCES:")
            for i, source in enumerate(result["sources"], 1):
                print(f"\n{i}. {source['metadata'].get('section', 'N/A')}")
                print(f"   File: {source['metadata'].get('source_file', 'N/A')}")

            print("\n" + "=" * 80 + "\n")

        except Exception as e:
            print(f"\nError: {e}\n")


if __name__ == "__main__":
    main()
