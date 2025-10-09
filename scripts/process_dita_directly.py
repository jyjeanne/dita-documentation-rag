"""
Process DITA files directly to extract content without DITA-OT
This is a fallback for when DITA-OT is not available or has issues
"""
import os
import json
from pathlib import Path
from lxml import etree
from bs4 import BeautifulSoup
import re

# Load environment
from dotenv import load_dotenv
load_dotenv()

DITA_SOURCE_DIR = Path(os.getenv("DITA_SOURCE_DIR"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "./output"))
PROCESSED_DIR = OUTPUT_DIR / "processed"

# Create output directory
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

def extract_text_from_dita(file_path):
    """Extract text content from a DITA file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Parse with BeautifulSoup for easier text extraction
        soup = BeautifulSoup(content, 'lxml-xml')

        # Get title
        title_elem = soup.find('title')
        title = title_elem.get_text(strip=True) if title_elem else file_path.stem

        # Get document type
        root = soup.find()
        doc_type = root.name if root else 'unknown'

        # Extract all text content, excluding metadata
        # Remove prolog, metadata sections
        for tag in soup.find_all(['prolog', 'metadata', 'data', 'draft-comment']):
            tag.decompose()

        # Get body content
        body = soup.find(['body', 'conbody', 'taskbody', 'refbody'])
        if body:
            text_content = body.get_text(separator='\n', strip=True)
        else:
            text_content = soup.get_text(separator='\n', strip=True)

        # Clean up excessive whitespace
        text_content = re.sub(r'\n\s*\n+', '\n\n', text_content)
        text_content = text_content.strip()

        return {
            'title': title,
            'content': text_content,
            'doc_type': doc_type,
            'source_file': str(file_path.relative_to(DITA_SOURCE_DIR))
        }

    except Exception as e:
        print(f"Warning: Error processing {file_path}: {e}")
        return None

def process_all_dita_files():
    """Process all DITA files in the source directory"""
    print("\n" + "="*80)
    print("Processing DITA Files Directly")
    print("="*80)
    print(f"Source: {DITA_SOURCE_DIR}")
    print(f"Output: {PROCESSED_DIR}")
    print()

    # Find all DITA files
    dita_files = []
    for ext in ['*.dita', '*.xml']:
        dita_files.extend(DITA_SOURCE_DIR.rglob(ext))

    # Filter out map files
    dita_files = [f for f in dita_files if not f.suffix in ['.ditamap', '.bookmap']]

    print(f"Found {len(dita_files)} DITA topic files")

    # Process each file
    documents = []
    processed_count = 0

    for file_path in dita_files:
        doc = extract_text_from_dita(file_path)
        if doc and doc['content']:
            documents.append(doc)
            processed_count += 1
            print(f"  [OK] {doc['source_file']} ({doc['doc_type']})")

    # Save to JSONL
    output_file = PROCESSED_DIR / "raw_documents.jsonl"
    with open(output_file, 'w', encoding='utf-8') as f:
        for doc in documents:
            f.write(json.dumps(doc, ensure_ascii=False) + '\n')

    print()
    print("="*80)
    print(f"[SUCCESS] Processed {processed_count} documents")
    print(f"[SUCCESS] Saved to: {output_file}")
    print("="*80)
    print()

    return output_file

if __name__ == "__main__":
    try:
        output_file = process_all_dita_files()
        print("\nNext step: Run document_processor.py to chunk the documents")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
