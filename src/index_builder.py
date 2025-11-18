"""Vector index builder for RAG system with retry logic"""

import warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)

# Note: ChromaDB telemetry is disabled in config.py

import json
from pathlib import Path
from typing import List, Optional, Any
from langchain.vectorstores import Chroma
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.schema import Document
from tqdm import tqdm
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)


class RAGIndexBuilder:
    """Build and manage vector index for RAG retrieval with retry logic"""

    def __init__(
        self,
        chunks_file: Optional[str] = None,
        persist_dir: Optional[str] = None,
        embedding_model: Optional[str] = None,
        persist_directory: Optional[Path] = None,
        collection_name: str = "dita_docs"
    ):
        """
        Initialize the index builder

        Args:
            chunks_file: Path to processed chunks JSONL file
            persist_dir: Directory to persist the vector store (deprecated, use persist_directory)
            embedding_model: Name of the embedding model to use
            persist_directory: Path object for persistence directory
            collection_name: Name of the ChromaDB collection
        """
        self.chunks_file = Path(chunks_file) if chunks_file else None
        self.persist_dir = str(persist_directory) if persist_directory else persist_dir
        self.collection_name = collection_name

        # Initialize embedding model
        model_name = embedding_model or "sentence-transformers/all-MiniLM-L6-v2"
        print(f"Loading embedding model: {model_name}")

        self.embeddings = HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((IOError, OSError)),
        reraise=True
    )
    def _load_jsonl_file(self, file_path: Path) -> List[str]:
        """
        Load JSONL file with retry logic for I/O errors

        Args:
            file_path: Path to JSONL file

        Returns:
            List of JSON lines as strings
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.readlines()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((IOError, OSError)),
        reraise=True
    )
    def _write_jsonl_file(self, file_path: Path, data: List[Any]) -> None:
        """
        Write JSONL file with retry logic

        Args:
            file_path: Path to output file
            data: List of objects to serialize
        """
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            for item in data:
                f.write(json.dumps(item, ensure_ascii=False) + '\n')

    def load_chunks(self) -> List[Document]:
        """
        Load chunks from JSONL file

        Returns:
            List of LangChain Document objects

        Raises:
            FileNotFoundError: If chunks file doesn't exist
            ValueError: If no valid documents loaded
        """
        if self.chunks_file is None:
            raise ValueError("chunks_file not specified")

        if not self.chunks_file.exists():
            raise FileNotFoundError(f"Chunks file not found: {self.chunks_file}")

        documents: List[Document] = []

        # Load with retry logic
        lines = self._load_jsonl_file(self.chunks_file)

        for line in tqdm(lines, desc="Loading chunks"):
            try:
                chunk = json.loads(line.strip())
                if not chunk.get('content'):
                    continue

                doc = Document(
                    page_content=chunk['content'],
                    metadata=chunk.get('metadata', {})
                )
                documents.append(doc)
            except json.JSONDecodeError as e:
                print(f"Error parsing line: {e}")
                continue

        print(f"Loaded {len(documents)} documents")
        return documents

    def load_documents_from_jsonl(self, file_path: Path) -> List[Document]:
        """
        Load documents from a JSONL file

        Args:
            file_path: Path to JSONL file

        Returns:
            List of Document objects
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        documents: List[Document] = []
        lines = self._load_jsonl_file(file_path)

        for line in tqdm(lines, desc="Loading documents"):
            try:
                chunk = json.loads(line.strip())
                if not chunk.get('content'):
                    continue

                doc = Document(
                    page_content=chunk['content'],
                    metadata=chunk.get('metadata', {})
                )
                documents.append(doc)
            except json.JSONDecodeError as e:
                print(f"Error parsing line: {e}")
                continue

        return documents

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((IOError, OSError)),
        reraise=True
    )
    def _persist_vectorstore(self, vectorstore: Chroma) -> None:
        """
        Persist vector store with retry logic

        Args:
            vectorstore: ChromaDB vector store to persist
        """
        vectorstore.persist()

    def build_index(self, documents: Optional[List[Document]] = None) -> Chroma:
        """
        Build vector index from documents

        Args:
            documents: Optional list of documents (loads from chunks_file if None)

        Returns:
            Chroma vector store instance

        Raises:
            ValueError: If no documents to index
        """
        if documents is None:
            print("[LOADING] Loading documents...")
            documents = self.load_chunks()

        if not documents:
            raise ValueError("No documents to index")

        print(f"[EMBEDDING] Creating embeddings for {len(documents)} documents...")
        print("This may take a few minutes...")

        # Create vector store
        vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings,
            persist_directory=self.persist_dir,
            collection_name=self.collection_name
        )

        # Persist with retry logic
        self._persist_vectorstore(vectorstore)
        print(f"[SUCCESS] Index created and saved to {self.persist_dir}")

        return vectorstore

    def load_existing_index(self) -> Chroma:
        """
        Load an existing vector index

        Returns:
            Chroma vector store instance

        Raises:
            FileNotFoundError: If index directory doesn't exist
        """
        if not Path(self.persist_dir).exists():
            raise FileNotFoundError(f"Index directory not found: {self.persist_dir}")

        print(f"Loading existing index from {self.persist_dir}...")

        vectorstore = Chroma(
            persist_directory=self.persist_dir,
            embedding_function=self.embeddings,
            collection_name=self.collection_name
        )

        print("[SUCCESS] Index loaded successfully")
        return vectorstore

    def get_collection_stats(self) -> dict:
        """
        Get statistics about the vector store collection

        Returns:
            Dictionary with collection statistics
        """
        try:
            vectorstore = self.load_existing_index()
            collection = vectorstore._collection
            return {
                "name": self.collection_name,
                "count": collection.count(),
                "persist_directory": self.persist_dir
            }
        except FileNotFoundError:
            return {
                "name": self.collection_name,
                "count": 0,
                "persist_directory": self.persist_dir,
                "status": "not_created"
            }


def main() -> None:
    """Main entry point for index building"""
    from config import Config

    builder = RAGIndexBuilder(
        chunks_file=str(Config.OUTPUT_DIR / "processed" / "processed_chunks.jsonl"),
        persist_directory=Config.CHROMA_DB_PATH,
        embedding_model=Config.EMBEDDING_MODEL,
        collection_name=Config.COLLECTION_NAME
    )

    builder.build_index()


if __name__ == "__main__":
    main()
