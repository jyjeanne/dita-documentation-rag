"""Main RAG system for querying DITA documentation"""

import os
# Disable ChromaDB telemetry before importing
os.environ['ANONYMIZED_TELEMETRY'] = 'False'

import warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)

from pathlib import Path
from typing import Dict, List
from langchain.vectorstores import Chroma
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.llms import LlamaCpp
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.callbacks.manager import CallbackManager
from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler
import re
from langdetect import detect, LangDetectException
from datetime import datetime
from logger import get_logger
from reranker import get_reranker
from prompt_templates import get_prompt_by_mode


class DITARAGSystem:
    """RAG system for querying DITA documentation"""

    def _detect_language(self, text: str) -> str:
        """
        Detect the language of the input text using langdetect

        Args:
            text: Input text to analyze

        Returns:
            Language code ('fr' or 'en')
        """
        try:
            # Use langdetect library for robust detection
            lang = detect(text)
            # Map to supported languages (fr or en)
            if lang in ['fr', 'en']:
                return lang
            # Default to French for other languages (since doc is in French)
            return 'fr'
        except LangDetectException:
            # Fallback to French if detection fails
            return 'fr'

    def __init__(
        self,
        model_path: str,
        chroma_db_path: str,
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        n_ctx: int = 4096,
        n_gpu_layers: int = 0,
        temperature: float = 0.1,
        max_tokens: int = 2000,
        retrieval_k: int = 4,
        prompt_mode: str = "default",
        use_reranker: bool = True
    ):
        """
        Initialize the DITA RAG system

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

        # Initialize logger and reranker
        self.logger = get_logger()
        self.reranker = get_reranker() if use_reranker else None

        # Initialize components
        print("Initializing RAG system...")
        self._init_embeddings()
        self._init_vectorstore()
        self._init_llm()
        self._init_qa_chain()
        print("[SUCCESS] RAG system ready!")

        # Log system initialization
        self.logger.log_system_event('system_initialized', {
            'model': str(model_path),
            'embedding_model': embedding_model,
            'retrieval_k': retrieval_k,
            'max_tokens': max_tokens
        })

    def _init_embeddings(self):
        """Initialize embedding model"""
        print(f"Loading embedding model: {self.embedding_model_name}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=self.embedding_model_name,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )

    def _init_vectorstore(self):
        """Load vector store"""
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

    def _init_llm(self):
        """Initialize local LLM"""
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

    def _init_qa_chain(self):
        """Initialize QA chain with RAG"""
        # Note: Prompt will be created dynamically based on detected language
        # in the query() method
        pass

    def _create_prompt_template(self, language: str) -> PromptTemplate:
        """
        Create prompt template based on detected language and mode

        Args:
            language: Language code ('fr' or 'en')

        Returns:
            PromptTemplate configured for the specified language and mode
        """
        # Use advanced prompt templates with few-shot examples
        return get_prompt_by_mode(language, self.prompt_mode)

    def query(self, question: str) -> Dict:
        """
        Query the RAG system with automatic language detection and logging

        Args:
            question: User question

        Returns:
            Dictionary with answer and source documents
        """
        start_time = datetime.now()

        try:
            # Detect language
            language = self._detect_language(question)
            print(f"\n[DETECTED LANGUAGE: {language.upper()}]")
            print(f"[SEARCHING] Searching documentation...\n")

            # Create language-specific prompt
            prompt = self._create_prompt_template(language)

            # Create QA chain with language-specific prompt
            qa_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=self.vectorstore.as_retriever(
                    search_kwargs={"k": self.retrieval_k}
                ),
                chain_type_kwargs={"prompt": prompt},
                return_source_documents=True
            )

            # Execute query
            result = qa_chain.invoke({"query": question})

            # Prepare initial sources
            sources = [
                {
                    "content": doc.page_content,
                    "metadata": doc.metadata
                }
                for doc in result["source_documents"]
            ]

            # Re-rank sources if enabled
            if self.use_reranker and sources:
                print(f"[RERANKING] Re-scoring {len(sources)} chunks...")
                sources = self.reranker.rerank_sources(question, sources, top_k=self.retrieval_k)

            # Truncate content for display
            display_sources = [
                {
                    "content": src["content"][:200] + "...",
                    "metadata": src["metadata"]
                }
                for src in sources
            ]

            # Calculate response time
            end_time = datetime.now()
            response_time = (end_time - start_time).total_seconds()

            answer = result["result"]

            # Log the query
            self.logger.log_query(
                question=question,
                language=language,
                num_chunks_retrieved=len(display_sources),
                response_time=response_time,
                answer_length=len(answer),
                sources=display_sources
            )

            return {
                "answer": answer,
                "sources": display_sources
            }

        except Exception as e:
            # Log error
            self.logger.log_error(
                error_type=type(e).__name__,
                error_message=str(e),
                context={'question': question}
            )
            raise

    def search_similar(self, query: str, k: int = 4) -> List[Dict]:
        """
        Search for similar documents without LLM generation

        Args:
            query: Search query
            k: Number of results to return

        Returns:
            List of similar documents with metadata
        """
        docs = self.vectorstore.similarity_search(query, k=k)

        return [
            {
                "content": doc.page_content,
                "metadata": doc.metadata
            }
            for doc in docs
        ]


def main():
    """Main entry point for RAG system"""
    from config import Config

    # Validate configuration
    try:
        Config.validate()
    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        return

    # Initialize RAG system
    rag = DITARAGSystem(
        model_path=str(Config.LLM_MODEL_PATH),
        chroma_db_path=str(Config.CHROMA_DB_PATH),
        embedding_model=Config.EMBEDDING_MODEL,
        n_ctx=Config.N_CTX,
        n_gpu_layers=Config.N_GPU_LAYERS,
        temperature=Config.TEMPERATURE,
        max_tokens=Config.MAX_TOKENS,
        retrieval_k=Config.RETRIEVAL_K
    )

    # Interactive query loop
    print("\n" + "="*80)
    print("DITA RAG System - Ready to answer questions!")
    print("Type 'exit' or 'quit' to stop")
    print("="*80 + "\n")

    while True:
        question = input("\n📝 Your question: ").strip()

        if question.lower() in ['exit', 'quit', 'q']:
            print("Goodbye!")
            break

        if not question:
            continue

        try:
            result = rag.query(question)

            print("\n" + "="*80)
            print("📄 SOURCES:")
            for i, source in enumerate(result["sources"], 1):
                print(f"\n{i}. {source['metadata'].get('section', 'N/A')}")
                print(f"   File: {source['metadata'].get('source_file', 'N/A')}")

            print("\n" + "="*80 + "\n")

        except Exception as e:
            print(f"\n❌ Error: {e}\n")


if __name__ == "__main__":
    main()
