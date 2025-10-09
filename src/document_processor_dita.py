"""Document processor adapted for direct DITA processing"""

import os
import json
from pathlib import Path
from typing import List, Dict
from langchain.text_splitter import RecursiveCharacterTextSplitter
from config import Config


class DITADocumentChunker:
    """Process raw DITA documents into RAG-ready chunks"""

    def __init__(self, input_file: str, output_dir: str, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize the document chunker

        Args:
            input_file: JSONL file with raw documents
            output_dir: Directory to save processed chunks
            chunk_size: Target size for each chunk
            chunk_overlap: Overlap between chunks
        """
        self.input_file = Path(input_file)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )

    def chunk_document(self, doc: Dict) -> List[Dict]:
        """
        Split a document into smaller chunks

        Args:
            doc: Document dictionary with title, content, metadata

        Returns:
            List of chunk dictionaries
        """
        # Add title to content for context
        full_content = f"# {doc['title']}\n\n{doc['content']}"

        # Split into chunks
        text_chunks = self.text_splitter.split_text(full_content)

        chunks = []
        for i, chunk_text in enumerate(text_chunks):
            chunk = {
                'content': chunk_text,
                'metadata': {
                    'source_file': doc['source_file'],
                    'title': doc['title'],
                    'type': doc['doc_type'],
                    'section': doc['title'],
                    'chunk_index': i,
                    'total_chunks': len(text_chunks)
                }
            }
            chunks.append(chunk)

        return chunks

    def process_all_documents(self) -> List[Dict]:
        """
        Process all documents from the input file

        Returns:
            List of all processed chunks
        """
        if not self.input_file.exists():
            raise FileNotFoundError(f"Input file not found: {self.input_file}")

        print("\n" + "="*80)
        print("Chunking Documents for RAG")
        print("="*80)
        print(f"Input: {self.input_file}")
        print(f"Chunk size: {self.text_splitter._chunk_size}")
        print(f"Chunk overlap: {self.text_splitter._chunk_overlap}")
        print()

        all_chunks = []
        doc_count = 0

        # Read documents from JSONL
        with open(self.input_file, 'r', encoding='utf-8') as f:
            for line in f:
                doc = json.loads(line)
                doc_count += 1

                # Chunk the document
                chunks = self.chunk_document(doc)
                all_chunks.extend(chunks)

                print(f"  [{doc_count}] {doc['source_file']} -> {len(chunks)} chunks")

        # Save chunks to JSONL
        output_file = self.output_dir / 'processed_chunks.jsonl'
        with open(output_file, 'w', encoding='utf-8') as f:
            for chunk in all_chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + '\n')

        print()
        print("="*80)
        print(f"[SUCCESS] Created {len(all_chunks)} chunks from {doc_count} documents")
        print(f"[SUCCESS] Saved to: {output_file}")
        print("="*80)
        print()

        return all_chunks


def main():
    """Main entry point for document processing"""

    input_file = Config.OUTPUT_DIR / "processed" / "raw_documents.jsonl"
    output_dir = Config.OUTPUT_DIR / "processed"

    chunker = DITADocumentChunker(
        input_file=str(input_file),
        output_dir=str(output_dir),
        chunk_size=Config.CHUNK_SIZE,
        chunk_overlap=Config.CHUNK_OVERLAP
    )

    chunker.process_all_documents()
    print("\nNext step: Run index_builder.py to create the vector index")


if __name__ == "__main__":
    main()
