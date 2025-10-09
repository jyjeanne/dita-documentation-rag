"""
Deduplication strategy for DITA topics before ChromaDB import
Removes redundant content to improve RAG quality and reduce storage
"""

import json
from pathlib import Path
from typing import List, Dict, Set
from collections import defaultdict
import hashlib


class DITADeduplicator:
    """Remove redundant content from DITA chunks before indexing"""

    def __init__(self, similarity_threshold: float = 0.9):
        """
        Initialize deduplicator

        Args:
            similarity_threshold: Threshold for considering content similar (0-1)
        """
        self.similarity_threshold = similarity_threshold
        self.stats = {
            'total_chunks': 0,
            'exact_duplicates': 0,
            'near_duplicates': 0,
            'empty_chunks': 0,
            'too_short': 0,
            'kept_chunks': 0
        }

    def _normalize_text(self, text: str) -> str:
        """
        Normalize text for comparison

        Args:
            text: Input text

        Returns:
            Normalized text
        """
        # Remove extra whitespace
        text = ' '.join(text.split())
        # Remove special characters, keep alphanumeric
        text = ''.join(c.lower() for c in text if c.isalnum() or c.isspace())
        return text.strip()

    def _compute_hash(self, text: str) -> str:
        """
        Compute hash for exact duplicate detection

        Args:
            text: Input text

        Returns:
            SHA256 hash
        """
        normalized = self._normalize_text(text)
        return hashlib.sha256(normalized.encode('utf-8')).hexdigest()

    def _jaccard_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate Jaccard similarity between two texts

        Args:
            text1: First text
            text2: Second text

        Returns:
            Similarity score (0-1)
        """
        words1 = set(self._normalize_text(text1).split())
        words2 = set(self._normalize_text(text2).split())

        if not words1 or not words2:
            return 0.0

        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))

        return intersection / union if union > 0 else 0.0

    def _is_meaningful_content(self, chunk: Dict) -> bool:
        """
        Check if chunk contains meaningful content

        Args:
            chunk: Chunk dictionary

        Returns:
            True if meaningful, False otherwise
        """
        content = chunk.get('content', '').strip()

        # Remove empty chunks
        if not content:
            self.stats['empty_chunks'] += 1
            return False

        # Remove very short chunks (likely navigation/metadata)
        if len(content) < 50:
            self.stats['too_short'] += 1
            return False

        # Check for common non-content patterns
        non_content_patterns = [
            'table of contents',
            'see also',
            'related topics',
            'next:',
            'previous:',
            'home',
            'navigation'
        ]

        content_lower = content.lower()
        if any(pattern in content_lower for pattern in non_content_patterns):
            return False

        return True

    def remove_exact_duplicates(self, chunks: List[Dict]) -> List[Dict]:
        """
        Remove exact duplicate chunks

        Args:
            chunks: List of chunk dictionaries

        Returns:
            Deduplicated list
        """
        seen_hashes: Set[str] = set()
        unique_chunks = []

        for chunk in chunks:
            content_hash = self._compute_hash(chunk['content'])

            if content_hash not in seen_hashes:
                seen_hashes.add(content_hash)
                unique_chunks.append(chunk)
            else:
                self.stats['exact_duplicates'] += 1

        return unique_chunks

    def remove_near_duplicates(self, chunks: List[Dict]) -> List[Dict]:
        """
        Remove near-duplicate chunks using Jaccard similarity

        Args:
            chunks: List of chunk dictionaries

        Returns:
            Deduplicated list
        """
        unique_chunks = []

        for i, chunk in enumerate(chunks):
            is_duplicate = False

            # Compare with already accepted chunks
            for unique_chunk in unique_chunks:
                similarity = self._jaccard_similarity(
                    chunk['content'],
                    unique_chunk['content']
                )

                if similarity >= self.similarity_threshold:
                    is_duplicate = True
                    self.stats['near_duplicates'] += 1
                    break

            if not is_duplicate:
                unique_chunks.append(chunk)

        return unique_chunks

    def group_by_source(self, chunks: List[Dict]) -> Dict[str, List[Dict]]:
        """
        Group chunks by source file

        Args:
            chunks: List of chunk dictionaries

        Returns:
            Dictionary mapping source files to chunks
        """
        grouped = defaultdict(list)

        for chunk in chunks:
            source_file = chunk['metadata'].get('source_file', 'unknown')
            grouped[source_file].append(chunk)

        return dict(grouped)

    def deduplicate(self, input_file: Path, output_file: Path) -> Dict:
        """
        Main deduplication pipeline

        Args:
            input_file: Path to input JSONL file
            output_file: Path to output JSONL file

        Returns:
            Statistics dictionary
        """
        print("\n" + "="*80)
        print("DITA Content Deduplication")
        print("="*80)
        print(f"Input: {input_file}")
        print(f"Output: {output_file}")
        print(f"Similarity threshold: {self.similarity_threshold}")
        print()

        # Load chunks
        chunks = []
        with open(input_file, 'r', encoding='utf-8') as f:
            for line in f:
                chunks.append(json.loads(line))

        self.stats['total_chunks'] = len(chunks)
        print(f"[LOADED] {len(chunks)} chunks")

        # Step 1: Filter non-meaningful content
        print("\n[STEP 1] Filtering non-meaningful content...")
        chunks = [c for c in chunks if self._is_meaningful_content(c)]
        print(f"  Kept: {len(chunks)} chunks")
        print(f"  Removed: {self.stats['empty_chunks']} empty, {self.stats['too_short']} too short")

        # Step 2: Remove exact duplicates
        print("\n[STEP 2] Removing exact duplicates...")
        chunks = self.remove_exact_duplicates(chunks)
        print(f"  Kept: {len(chunks)} chunks")
        print(f"  Removed: {self.stats['exact_duplicates']} exact duplicates")

        # Step 3: Remove near-duplicates (slower, optional)
        print("\n[STEP 3] Removing near-duplicates...")
        print("  (This may take a few minutes...)")
        chunks = self.remove_near_duplicates(chunks)
        print(f"  Kept: {len(chunks)} chunks")
        print(f"  Removed: {self.stats['near_duplicates']} near-duplicates")

        self.stats['kept_chunks'] = len(chunks)

        # Save deduplicated chunks
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            for chunk in chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + '\n')

        # Print summary
        print("\n" + "="*80)
        print("DEDUPLICATION SUMMARY")
        print("="*80)
        print(f"Total input chunks:      {self.stats['total_chunks']}")
        print(f"Empty/too short:         {self.stats['empty_chunks'] + self.stats['too_short']}")
        print(f"Exact duplicates:        {self.stats['exact_duplicates']}")
        print(f"Near duplicates:         {self.stats['near_duplicates']}")
        print(f"Final chunks:            {self.stats['kept_chunks']}")
        reduction = (1 - self.stats['kept_chunks'] / self.stats['total_chunks']) * 100
        print(f"Reduction:               {reduction:.1f}%")
        print("="*80)
        print()

        return self.stats


def main():
    """Main entry point"""
    from config import Config

    input_file = Config.OUTPUT_DIR / "processed" / "processed_chunks.jsonl"
    output_file = Config.OUTPUT_DIR / "processed" / "deduplicated_chunks.jsonl"

    # Create deduplicator with 90% similarity threshold
    deduplicator = DITADeduplicator(similarity_threshold=0.9)

    # Run deduplication
    stats = deduplicator.deduplicate(input_file, output_file)

    print(f"[SUCCESS] Deduplicated chunks saved to: {output_file}")
    print("\nNext step: Update index_builder.py to use deduplicated_chunks.jsonl")


if __name__ == "__main__":
    main()
