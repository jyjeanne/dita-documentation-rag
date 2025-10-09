"""
Complete pipeline with deduplication:
1. Process DITA files
2. Chunk documents
3. Deduplicate content
4. Build vector index
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import Config
from deduplicator import DITADeduplicator
from index_builder import RAGIndexBuilder


def main():
    """Run complete pipeline with deduplication"""

    print("\n" + "="*80)
    print("DITA RAG PIPELINE WITH DEDUPLICATION")
    print("="*80)
    print()

    # Step 1: Deduplication
    print("[PHASE 1/2] Deduplication")
    print("-" * 80)

    input_file = Config.OUTPUT_DIR / "processed" / "processed_chunks.jsonl"
    dedup_file = Config.OUTPUT_DIR / "processed" / "deduplicated_chunks.jsonl"

    if not input_file.exists():
        print(f"[ERROR] Input file not found: {input_file}")
        print("\nPlease run these commands first:")
        print("  1. uv run python scripts/process_dita_directly.py")
        print("  2. uv run python src/document_processor_dita.py")
        return 1

    deduplicator = DITADeduplicator(similarity_threshold=0.85)
    stats = deduplicator.deduplicate(input_file, dedup_file)

    # Step 2: Build index
    print("\n[PHASE 2/2] Building Vector Index")
    print("-" * 80)

    builder = RAGIndexBuilder(
        chunks_file=str(dedup_file),
        persist_dir=str(Config.CHROMA_DB_PATH),
        embedding_model=Config.EMBEDDING_MODEL
    )

    builder.build_index()

    # Final summary
    print("\n" + "="*80)
    print("PIPELINE COMPLETE")
    print("="*80)
    print(f"Original chunks:         {stats['total_chunks']}")
    print(f"After deduplication:     {stats['kept_chunks']}")
    print(f"Indexed in ChromaDB:     {stats['kept_chunks']}")
    print(f"Database location:       {Config.CHROMA_DB_PATH}")
    print("="*80)
    print("\n[SUCCESS] Ready to query! Run: uv run python app.py")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
