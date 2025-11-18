"""
Pytest configuration and shared fixtures for DITA RAG tests
"""

import sys
from pathlib import Path

import pytest

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


@pytest.fixture
def sample_query():
    """Sample query for testing"""
    return "Comment créer un nouveau fichier DITA?"


@pytest.fixture
def sample_chunks():
    """Sample document chunks for testing"""
    return [
        {
            "content": "Pour créer un fichier DITA, utilisez le menu Fichier > Nouveau.",
            "metadata": {
                "source": "guide_dita.dita",
                "chunk_index": 0,
                "doc_type": "task"
            }
        },
        {
            "content": "DITA is an XML-based architecture for authoring and publishing.",
            "metadata": {
                "source": "intro_dita.dita",
                "chunk_index": 1,
                "doc_type": "concept"
            }
        }
    ]


@pytest.fixture
def temp_config(tmp_path):
    """Temporary configuration for testing"""
    return {
        "chroma_db_path": tmp_path / "chroma_db",
        "output_dir": tmp_path / "output",
        "logs_dir": tmp_path / "logs"
    }
