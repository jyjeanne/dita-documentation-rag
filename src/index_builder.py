"""Vector index builder for RAG system"""

import os
# Disable ChromaDB telemetry before importing
os.environ['ANONYMIZED_TELEMETRY'] = 'False'

import warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)

import json
from pathlib import Path
from typing import List
from langchain.vectorstores import Chroma
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.schema import Document
from tqdm import tqdm


class RAGIndexBuilder:
    """Build and manage vector index for RAG retrieval"""

    def __init__(self, chunks_file: str, persist_dir: str, embedding_model: str = None):
        """
        Initialize the index builder

        Args:
            chunks_file: Path to processed chunks JSONL file
            persist_dir: Directory to persist the vector store
            embedding_model: Name of the embedding model to use
        """
        self.chunks_file = Path(chunks_file)
        self.persist_dir = persist_dir

        # Initialize embedding model
        model_name = embedding_model or "sentence-transformers/all-MiniLM-L6-v2"
        print(f"Loading embedding model: {model_name}")

        self.embeddings = HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )

    def load_chunks(self) -> List[Document]:
        """
        Load chunks from JSONL file

        Returns:
            List of LangChain Document objects
        """
        if not self.chunks_file.exists():
            raise FileNotFoundError(f"Chunks file not found: {self.chunks_file}")

        documents = []

        with open(self.chunks_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        for line in tqdm(lines, desc="Loading chunks"):
            try:
                chunk = json.loads(line)
                doc = Document(
                    page_content=chunk['content'],
                    metadata=chunk['metadata']
                )
                documents.append(doc)
            except json.JSONDecodeError as e:
                print(f"Error parsing line: {e}")
                continue

        print(f"Loaded {len(documents)} documents")
        return documents

    def build_index(self):
        """
        Build vector index from documents

        Returns:
            Chroma vector store instance
        """
        print("[LOADING] Loading documents...")
        documents = self.load_chunks()

        if not documents:
            raise ValueError("No documents to index")

        print(f"[EMBEDDING] Creating embeddings for {len(documents)} documents...")
        print("This may take a few minutes...")

        vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings,
            persist_directory=self.persist_dir,
            collection_name="dita_docs"
        )

        vectorstore.persist()
        print(f"[SUCCESS] Index created and saved to {self.persist_dir}")

        return vectorstore

    def load_existing_index(self):
        """
        Load an existing vector index

        Returns:
            Chroma vector store instance
        """
        if not Path(self.persist_dir).exists():
            raise FileNotFoundError(f"Index directory not found: {self.persist_dir}")

        print(f"Loading existing index from {self.persist_dir}...")

        vectorstore = Chroma(
            persist_directory=self.persist_dir,
            embedding_function=self.embeddings,
            collection_name="dita_docs"
        )

        print("[SUCCESS] Index loaded successfully")
        return vectorstore


def main():
    """Main entry point for index building"""
    from config import Config

    builder = RAGIndexBuilder(
        chunks_file=Config.OUTPUT_DIR / "processed" / "processed_chunks.jsonl",
        persist_dir=str(Config.CHROMA_DB_PATH),
        embedding_model=Config.EMBEDDING_MODEL
    )

    builder.build_index()


if __name__ == "__main__":
    main()
