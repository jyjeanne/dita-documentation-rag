"""
Test quality improvements (few-shot prompts + re-ranking)
Compare results before and after optimizations
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from rag_system import DITARAGSystem
from config import Config


def test_prompt_modes():
    """Test different prompt modes"""

    print("\n" + "="*80)
    print("TESTING PROMPT MODES")
    print("="*80)

    test_question = "Qu'est-ce que XML ?"

    modes = ["default", "beginner", "expert", "structured"]

    for mode in modes:
        print(f"\n{'-'*80}")
        print(f"MODE: {mode.upper()}")
        print(f"{'-'*80}")

        rag = DITARAGSystem(
            model_path=str(Config.LLM_MODEL_PATH),
            chroma_db_path=str(Config.CHROMA_DB_PATH),
            embedding_model=Config.EMBEDDING_MODEL,
            n_ctx=Config.N_CTX,
            n_gpu_layers=Config.N_GPU_LAYERS,
            temperature=Config.TEMPERATURE,
            max_tokens=Config.MAX_TOKENS,
            retrieval_k=Config.RETRIEVAL_K,
            prompt_mode=mode,
            use_reranker=True
        )

        result = rag.query(test_question)
        print(f"\nANSWER:")
        print(result['answer'])
        print(f"\n{'-'*80}\n")


def test_reranker_impact():
    """Test impact of re-ranking"""

    print("\n" + "="*80)
    print("TESTING RE-RANKER IMPACT")
    print("="*80)

    test_questions = [
        ("Comment créer un fichier DITA ?", "fr"),
        ("What is the difference between a topic and a map?", "en")
    ]

    for question, lang in test_questions:
        print(f"\n{'-'*80}")
        print(f"QUESTION: {question}")
        print(f"{'-'*80}")

        # Test WITHOUT re-ranker
        print("\n[WITHOUT RE-RANKER]")
        rag_no_rerank = DITARAGSystem(
            model_path=str(Config.LLM_MODEL_PATH),
            chroma_db_path=str(Config.CHROMA_DB_PATH),
            embedding_model=Config.EMBEDDING_MODEL,
            n_ctx=Config.N_CTX,
            n_gpu_layers=Config.N_GPU_LAYERS,
            temperature=Config.TEMPERATURE,
            max_tokens=Config.MAX_TOKENS,
            retrieval_k=Config.RETRIEVAL_K,
            prompt_mode="default",
            use_reranker=False
        )

        result_no_rerank = rag_no_rerank.query(question)
        print(f"Sources: {[s['metadata']['title'] for s in result_no_rerank['sources']]}")

        # Test WITH re-ranker
        print("\n[WITH RE-RANKER]")
        rag_with_rerank = DITARAGSystem(
            model_path=str(Config.LLM_MODEL_PATH),
            chroma_db_path=str(Config.CHROMA_DB_PATH),
            embedding_model=Config.EMBEDDING_MODEL,
            n_ctx=Config.N_CTX,
            n_gpu_layers=Config.N_GPU_LAYERS,
            temperature=Config.TEMPERATURE,
            max_tokens=Config.MAX_TOKENS,
            retrieval_k=Config.RETRIEVAL_K,
            prompt_mode="default",
            use_reranker=True
        )

        result_with_rerank = rag_with_rerank.query(question)
        print(f"Sources: {[s['metadata']['title'] for s in result_with_rerank['sources']]}")

        print(f"\n{'-'*80}\n")


def main():
    """Run all tests"""

    print("\n" + "="*80)
    print("PHASE 2 QUALITY IMPROVEMENTS - TEST SUITE")
    print("="*80)

    # Test 1: Different prompt modes
    test_prompt_modes()

    # Test 2: Re-ranker impact
    test_reranker_impact()

    print("\n" + "="*80)
    print("TESTS COMPLETED")
    print("="*80)


if __name__ == "__main__":
    main()
