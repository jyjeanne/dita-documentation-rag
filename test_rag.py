"""Quick test of RAG system with deduplicated data"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from rag_system import DITARAGSystem
from config import Config


def test_questions():
    """Test RAG with sample questions"""

    # Initialize RAG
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

    # Test questions
    questions = [
        ("French", "Qu'est-ce que XML ?"),
        ("English", "What is DITA?"),
        ("French", "Comment creer un fichier DITA ?")
    ]

    for lang, question in questions:
        print("\n" + "="*80)
        print(f"TEST [{lang}]: {question}")
        print("="*80)

        result = rag.query(question)

        print("\nANSWER:")
        print("-"*80)
        print(result['answer'])

        print("\n\nSOURCES:")
        print("-"*80)
        for i, src in enumerate(result['sources'], 1):
            title = src['metadata'].get('title', 'N/A')
            source_file = src['metadata'].get('source_file', 'N/A')
            print(f"{i}. {title}")
            print(f"   File: {source_file}")

        print("="*80)


if __name__ == "__main__":
    test_questions()
