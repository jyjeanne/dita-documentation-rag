# DITA RAG System

Retrieval-Augmented Generation (RAG) system for querying DITA documentation with local LLM execution.

## 📋 Overview

This system allows you to intelligently query DITA technical documentation using:
- Local LLM (Mistral 7B recommended)
- Vector embeddings for semantic search
- RAG pipeline for accurate, source-cited responses

## 🏗️ Architecture

```
DITA Maps/Topics → DITA-OT Markdown → Document Processing →
Vector Index (ChromaDB) → RAG Query Engine → Contextualized Answers
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- 8GB RAM minimum (16GB recommended)
- DITA-OT 4.1.2+ (for DITA transformation)

### Installation

1. **Clone and setup environment**
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

2. **Configure environment**
```bash
# Copy example config
cp .env.example .env

# Edit .env with your paths
# Update DITA_OT_HOME, DITA_SOURCE_DIR, etc.
```

3. **Download LLM model**
```bash
# Download Mistral 7B (recommended, ~5.1 GB)
bash scripts/download_model.sh

# Or manually download from HuggingFace:
# https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF
```

### Build the Index

Run the complete pipeline to process your DITA documentation:

```bash
bash scripts/run_pipeline.sh
```

This will:
1. Transform DITA → Markdown (DITA-OT)
2. Process and chunk documents
3. Build vector index (ChromaDB)

### Query the System

```bash
# Interactive CLI
python app.py

# Or directly
python src/rag_system.py
```

## 📁 Project Structure

```
dita-documentation-rag/
├── src/                      # Core Python modules
│   ├── config.py            # Configuration management
│   ├── document_processor.py # DITA document processing
│   ├── index_builder.py     # Vector index builder
│   └── rag_system.py        # Main RAG query engine
│
├── scripts/                  # Utility scripts
│   ├── dita-to-markdown.sh  # DITA-OT transformation
│   ├── download_model.sh    # Model download helper
│   └── run_pipeline.sh      # Complete pipeline
│
├── output/                   # Processing outputs
│   ├── markdown/            # DITA-OT markdown output
│   └── processed/           # Processed chunks
│
├── data/                     # Persistent data
│   └── chroma_db/           # Vector store
│
├── models/                   # LLM models (not versioned)
│
├── app.py                   # CLI application
├── requirements.txt         # Python dependencies
├── .env.example            # Example configuration
└── README.md
```

## 🔧 Configuration

Key settings in `.env`:

```bash
# LLM Model
LLM_MODEL_PATH=./models/mistral-7b-instruct-v0.2.Q5_K_M.gguf
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# Performance
N_CTX=4096              # Context window size
N_GPU_LAYERS=0          # 0=CPU only, 35+=GPU acceleration
TEMPERATURE=0.1         # Lower = more focused
MAX_TOKENS=2000         # Max response length

# RAG
RETRIEVAL_K=4           # Number of chunks to retrieve
```

## 📊 Data Requirements

| Documentation Size | Topics | Quality | Indexing Time |
|-------------------|--------|---------|---------------|
| **Minimal MVP** | 50-100 | 65-75% | 3-5 min |
| **Recommended** | 300-500 | 80-90% | 10-15 min |
| **Optimal** | 1000+ | 90-95% | 30+ min |

**Note**: RAG works well with small datasets (50+ topics). Quality improves with volume but start small!

## 🎯 Usage Examples

### Interactive CLI

```bash
$ python app.py

💬 Ask a question: How do I configure LDAP authentication?

🔍 Searching documentation...

[Answer with context from LLM...]

📚 SOURCES:
[1] LDAP Configuration
    File: admin/authentication/ldap-setup.md
    Type: task
```

### Programmatic Usage

```python
from src.rag_system import DITARAGSystem
from src.config import Config

# Initialize
rag = DITARAGSystem(
    model_path=str(Config.LLM_MODEL_PATH),
    chroma_db_path=str(Config.CHROMA_DB_PATH)
)

# Query
result = rag.query("How do I install the product?")
print(result["answer"])

# Search without LLM
docs = rag.search_similar("installation steps", k=5)
```

## 🔄 Updating Documentation

When your DITA content changes:

```bash
# Re-run the pipeline
bash scripts/run_pipeline.sh

# Or step-by-step:
bash scripts/dita-to-markdown.sh
python src/document_processor.py
python src/index_builder.py
```

## 🚀 Performance Optimization

### CPU Only (Default)
- Set `N_GPU_LAYERS=0`
- ~10-15 sec per query
- Works on any machine

### GPU Acceleration
- Install CUDA/ROCm
- Set `N_GPU_LAYERS=35` (or higher)
- ~3-5 sec per query
- Requires NVIDIA/AMD GPU with 6GB+ VRAM

### Memory Optimization
- Reduce `N_CTX` if OOM errors occur
- Use smaller model (Phi-3 Mini ~2.3GB)
- Adjust `RETRIEVAL_K` to retrieve fewer chunks

## 🧪 Testing

```bash
# Run tests (when implemented)
pytest tests/

# Manual test
python src/rag_system.py
```

## 📝 Development Workflow

1. **Add/Update DITA content** in `dita-source/`
2. **Run transformation**: `bash scripts/dita-to-markdown.sh`
3. **Process documents**: `python src/document_processor.py`
4. **Rebuild index**: `python src/index_builder.py`
5. **Test queries**: `python app.py`

## 🐛 Troubleshooting

### "Model not found"
- Run `bash scripts/download_model.sh`
- Or manually download and place in `models/` directory

### "Vector store not found"
- Run `bash scripts/run_pipeline.sh` to build the index
- Ensure `output/processed/processed_chunks.jsonl` exists

### "DITA-OT not found"
- Install DITA-OT from https://www.dita-ot.org/
- Update `DITA_OT_HOME` in `.env`

### Slow queries
- Enable GPU acceleration (`N_GPU_LAYERS=35`)
- Reduce `N_CTX` or `MAX_TOKENS`
- Use a smaller/faster model

### Poor answer quality
- Increase `RETRIEVAL_K` (retrieve more context)
- Improve DITA documentation quality
- Add more documentation volume
- Adjust prompt template in `rag_system.py`

## 📚 Resources

- [LangChain Documentation](https://python.langchain.com/docs/)
- [ChromaDB Documentation](https://docs.trychroma.com/)
- [DITA-OT Documentation](https://www.dita-ot.org/)
- [Mistral AI Models](https://huggingface.co/mistralai)

## 🤝 Contributing

This is a project template. Customize as needed for your use case.

## 📄 License

[Apache License 2.0]

## 🙋 Support

For issues or questions:
1. Check the troubleshooting section
2. Review configuration in `.env`
3. Consult the specifications document
