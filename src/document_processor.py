"""Document processor for DITA to RAG chunks"""

import os
import re
import json
from pathlib import Path
from typing import List, Dict, Tuple
import yaml


class DITADocumentProcessor:
    """Process DITA markdown documents into RAG-ready chunks"""

    def __init__(self, markdown_dir: str, output_dir: str):
        """
        Initialize the document processor

        Args:
            markdown_dir: Directory containing markdown files from DITA-OT
            output_dir: Directory to save processed chunks
        """
        self.markdown_dir = Path(markdown_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def extract_frontmatter(self, content: str) -> Tuple[Dict, str]:
        """
        Extract YAML frontmatter metadata from markdown

        Args:
            content: Raw markdown content

        Returns:
            Tuple of (metadata dict, body content)
        """
        pattern = r'^---\n(.*?)\n---\n(.*)$'
        match = re.match(pattern, content, re.DOTALL)

        if match:
            try:
                metadata = yaml.safe_load(match.group(1))
                body = match.group(2)
                return metadata or {}, body
            except yaml.YAMLError:
                return {}, content
        return {}, content

    def chunk_by_headers(self, content: str, metadata: Dict) -> List[Dict]:
        """
        Split content into chunks based on markdown headers

        Args:
            content: Markdown body content
            metadata: Document metadata

        Returns:
            List of chunk dictionaries with content and metadata
        """
        chunks = []
        sections = re.split(r'\n(#{1,3})\s+(.+?)\n', content)

        current_chunk = ""
        current_title = metadata.get('title', 'Document')

        for i in range(0, len(sections), 3):
            if i == 0 and sections[i].strip():
                current_chunk = sections[i]
            elif i + 2 < len(sections):
                # Save previous chunk
                if current_chunk.strip():
                    chunks.append({
                        'content': current_chunk.strip(),
                        'metadata': {
                            **metadata,
                            'section': current_title
                        }
                    })

                # Start new chunk
                level = len(sections[i + 1])
                current_title = sections[i + 2]
                current_chunk = f"{'#' * level} {current_title}\n\n"
                if i + 3 < len(sections):
                    current_chunk += sections[i + 3]

        # Save last chunk
        if current_chunk.strip():
            chunks.append({
                'content': current_chunk.strip(),
                'metadata': {
                    **metadata,
                    'section': current_title
                }
            })

        return chunks

    def process_all_documents(self) -> List[Dict]:
        """
        Process all markdown documents in the directory

        Returns:
            List of all processed chunks
        """
        all_chunks = []

        if not self.markdown_dir.exists():
            raise FileNotFoundError(f"Markdown directory not found: {self.markdown_dir}")

        md_files = list(self.markdown_dir.rglob('*.md'))

        if not md_files:
            raise ValueError(f"No markdown files found in: {self.markdown_dir}")

        print(f"Processing {len(md_files)} markdown files...")

        for md_file in md_files:
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                metadata, body = self.extract_frontmatter(content)
                metadata['source_file'] = str(md_file.relative_to(self.markdown_dir))

                chunks = self.chunk_by_headers(body, metadata)
                all_chunks.extend(chunks)

            except Exception as e:
                print(f"Error processing {md_file}: {e}")
                continue

        # Save chunks to JSONL file
        output_file = self.output_dir / 'processed_chunks.jsonl'
        with open(output_file, 'w', encoding='utf-8') as f:
            for chunk in all_chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + '\n')

        print(f"✅ {len(all_chunks)} chunks created in {output_file}")
        return all_chunks


def main():
    """Main entry point for document processing"""
    from config import Config

    processor = DITADocumentProcessor(
        markdown_dir=Config.OUTPUT_DIR / "markdown",
        output_dir=Config.OUTPUT_DIR / "processed"
    )

    processor.process_all_documents()


if __name__ == "__main__":
    main()
