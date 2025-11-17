"""Configuration management for DITA RAG System"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Suppress ChromaDB telemetry (centralized here to avoid duplication)
os.environ['ANONYMIZED_TELEMETRY'] = 'False'
os.environ['CHROMA_TELEMETRY'] = 'False'


class Config:
    """Configuration class for RAG system"""

    # Paths
    DITA_OT_HOME = os.getenv("DITA_OT_HOME", "/opt/dita-ot-4.1.2")
    DITA_SOURCE_DIR = Path(os.getenv("DITA_SOURCE_DIR", "./dita-source"))
    OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "./output"))
    CHROMA_DB_PATH = Path(os.getenv("CHROMA_DB_PATH", "./data/chroma_db"))

    # Models
    LLM_MODEL_PATH = Path(os.getenv("LLM_MODEL_PATH", "./models/mistral-7b-instruct-v0.2.Q5_K_M.gguf"))
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

    # LLM Configuration
    N_CTX = int(os.getenv("N_CTX", "4096"))
    N_GPU_LAYERS = int(os.getenv("N_GPU_LAYERS", "0"))
    TEMPERATURE = float(os.getenv("TEMPERATURE", "0.1"))
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", "2000"))

    # RAG Configuration
    RETRIEVAL_K = int(os.getenv("RETRIEVAL_K", "4"))
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))

    @classmethod
    def validate(cls):
        """Validate configuration"""
        errors = []

        if not cls.LLM_MODEL_PATH.exists():
            errors.append(f"LLM model not found at: {cls.LLM_MODEL_PATH}")

        if not cls.DITA_SOURCE_DIR.exists():
            errors.append(f"DITA source directory not found: {cls.DITA_SOURCE_DIR}")

        if errors:
            raise ValueError("\n".join(errors))

        return True
