# DITA RAG System - Development Steps

Complete implementation guide for building the DITA RAG system from scratch.

---

## 📋 Overview

This document outlines the step-by-step development process for implementing a local RAG system for DITA documentation.

**Estimated Total Time**: 2-4 weeks (depending on data volume and experience)

---

## Phase 1: Environment Setup (Day 1)

### Step 1.1: Project Initialization
**Estimated Time**: 30 minutes

```bash
# Create project structure
mkdir -p dita-documentation-rag/{src,scripts,output,data,models,tests,notebooks}
cd dita-documentation-rag

# Initialize git
git init
```

**Deliverables**:
- ✅ Project directory structure
- ✅ Git repository initialized

---

### Step 1.2: Python Environment
**Estimated Time**: 30 minutes

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

**Key Dependencies**:
- `langchain` - RAG orchestration
- `chromadb` - Vector database
- `llama-cpp-python` - LLM inference
- `sentence-transformers` - Embeddings
- `lxml`, `beautifulsoup4` - DITA processing

**Deliverables**:
- ✅ Virtual environment configured
- ✅ All dependencies installed
- ✅ Environment activated

---

### Step 1.3: Configuration Setup
**Estimated Time**: 15 minutes

```bash
# Copy example config
cp .env.example .env

# Edit with your settings
nano .env
```

**Required Configuration**:
- `DITA_OT_HOME` - Path to DITA-OT installation
- `DITA_SOURCE_DIR` - Your DITA source directory
- Model paths and parameters

**Deliverables**:
- ✅ `.env` file configured
- ✅ Configuration validated

---

## Phase 2: DITA-OT Setup (Day 1-2)

### Step 2.1: Install DITA-OT
**Estimated Time**: 30 minutes

```bash
# Download DITA-OT
wget https://github.com/dita-ot/dita-ot/releases/download/4.1.2/dita-ot-4.1.2.zip
unzip dita-ot-4.1.2.zip -d /opt/
export DITA_OT_HOME=/opt/dita-ot-4.1.2

# Test installation
$DITA_OT_HOME/bin/dita --version
```

**Deliverables**:
- ✅ DITA-OT installed
- ✅ Command-line working
- ✅ Path configured in `.env`

---

### Step 2.2: Test DITA Transformation
**Estimated Time**: 1 hour

```bash
# Test with sample DITA map
$DITA_OT_HOME/bin/dita \
  --input=dita-source/maps/test.ditamap \
  --format=markdown \
  --output=output/test-markdown
```

**Test Checklist**:
- [ ] Markdown files generated
- [ ] Structure preserved
- [ ] Links resolved
- [ ] Metadata retained

**Deliverables**:
- ✅ Successful test transformation
- ✅ Markdown output validated

---

## Phase 3: Core Module Development (Day 3-5)

### Step 3.1: Configuration Module
**File**: `src/config.py`
**Estimated Time**: 1 hour

**Implementation Steps**:
1. Load environment variables with `python-dotenv`
2. Create Config class with typed attributes
3. Add validation method
4. Test configuration loading

**Key Features**:
```python
class Config:
    DITA_OT_HOME: str
    LLM_MODEL_PATH: Path
    CHROMA_DB_PATH: Path

    @classmethod
    def validate(cls):
        # Validate paths exist
        # Check required settings
```

**Testing**:
```bash
python -c "from src.config import Config; Config.validate()"
```

**Deliverables**:
- ✅ `config.py` implemented
- ✅ All settings loaded
- ✅ Validation working

---

### Step 3.2: Document Processor
**File**: `src/document_processor.py`
**Estimated Time**: 4 hours

**Implementation Steps**:

1. **Frontmatter Extraction** (1 hour)
   - Parse YAML frontmatter
   - Extract metadata (id, type, title)
   - Handle missing frontmatter

2. **Content Chunking** (2 hours)
   - Split by markdown headers
   - Preserve section hierarchy
   - Maintain metadata per chunk

3. **Batch Processing** (1 hour)
   - Process all markdown files
   - Generate JSONL output
   - Error handling

**Key Features**:
```python
class DITADocumentProcessor:
    def extract_frontmatter(content: str) -> (dict, str)
    def chunk_by_headers(content: str, metadata: dict) -> List[dict]
    def process_all_documents() -> List[dict]
```

**Testing**:
```bash
# Process test documents
python src/document_processor.py

# Verify output
cat output/processed/processed_chunks.jsonl | head -n 5
```

**Deliverables**:
- ✅ Document processor implemented
- ✅ Chunking strategy working
- ✅ JSONL output generated
- ✅ Metadata preserved

---

### Step 3.3: Vector Index Builder
**File**: `src/index_builder.py`
**Estimated Time**: 3 hours

**Implementation Steps**:

1. **Embedding Model Setup** (1 hour)
   - Initialize HuggingFace embeddings
   - Test model loading
   - Verify embedding dimensions

2. **ChromaDB Integration** (1 hour)
   - Initialize Chroma client
   - Create collection
   - Configure persistence

3. **Index Building** (1 hour)
   - Load chunks from JSONL
   - Generate embeddings (batched)
   - Store in Chroma
   - Add progress bar

**Key Features**:
```python
class RAGIndexBuilder:
    def load_chunks() -> List[Document]
    def build_index() -> Chroma
    def load_existing_index() -> Chroma
```

**Testing**:
```bash
# Build index
python src/index_builder.py

# Verify index size
python -c "from src.index_builder import RAGIndexBuilder; \
           builder = RAGIndexBuilder('...', '...'); \
           store = builder.load_existing_index(); \
           print(store._collection.count())"
```

**Deliverables**:
- ✅ Index builder implemented
- ✅ Embeddings generated
- ✅ ChromaDB persisted
- ✅ Index loadable

---

### Step 3.4: RAG Query System
**File**: `src/rag_system.py`
**Estimated Time**: 4 hours

**Implementation Steps**:

1. **Component Initialization** (1 hour)
   - Load embeddings model
   - Load vector store
   - Initialize LLM (llama-cpp)

2. **Retrieval Setup** (1 hour)
   - Configure similarity search
   - Set retrieval parameters (k=4)
   - Test retrieval

3. **Prompt Engineering** (1 hour)
   - Design prompt template
   - Format context injection
   - Handle multi-language (FR/EN)

4. **QA Chain** (1 hour)
   - Configure RetrievalQA
   - Add streaming callbacks
   - Return sources

**Key Features**:
```python
class DITARAGSystem:
    def query(question: str) -> dict:
        # Returns: {answer, sources}

    def search_similar(query: str, k: int) -> List[dict]:
        # Similarity search only
```

**Testing**:
```bash
# Test query
python src/rag_system.py

# Interactive test
>>> rag = DITARAGSystem(...)
>>> result = rag.query("Test question?")
>>> print(result["answer"])
```

**Deliverables**:
- ✅ RAG system implemented
- ✅ LLM responding
- ✅ Sources returned
- ✅ Streaming working

---

## Phase 4: Model Setup (Day 6-7)

### Step 4.1: Download LLM Model
**Estimated Time**: 30 min - 2 hours (depending on connection)

```bash
# Option 1: Use script
bash scripts/download_model.sh

# Option 2: Manual download
pip install huggingface-hub
huggingface-cli download TheBloke/Mistral-7B-Instruct-v0.2-GGUF \
  mistral-7b-instruct-v0.2.Q5_K_M.gguf \
  --local-dir ./models
```

**Model Options**:
- **Mistral 7B Q5_K_M** (5.1 GB) - Recommended
- **Llama 3.1 8B** (5.7 GB) - Better performance
- **Phi-3 Mini** (2.3 GB) - Lightweight

**Deliverables**:
- ✅ Model downloaded
- ✅ Model path in `.env`
- ✅ Model loadable

---

### Step 4.2: Test LLM Inference
**Estimated Time**: 1 hour

```python
from llama_cpp import Llama

# Test loading
llm = Llama(
    model_path="models/mistral-7b-instruct-v0.2.Q5_K_M.gguf",
    n_ctx=4096,
    n_gpu_layers=0
)

# Test generation
response = llm("Test prompt", max_tokens=100)
print(response)
```

**Performance Benchmarks**:
- CPU: ~10-15 sec per response
- GPU: ~3-5 sec per response

**Deliverables**:
- ✅ Model loads successfully
- ✅ Inference working
- ✅ Performance acceptable

---

## Phase 5: Pipeline Integration (Day 8-9)

### Step 5.1: DITA Transformation Script
**File**: `scripts/dita-to-markdown.sh`
**Estimated Time**: 2 hours

**Implementation**:
- Read config from `.env`
- Validate DITA-OT installation
- Run transformation with error handling
- Output to configured directory

**Testing**:
```bash
bash scripts/dita-to-markdown.sh
ls output/markdown/  # Verify files
```

**Deliverables**:
- ✅ Script working
- ✅ Error handling
- ✅ Output validated

---

### Step 5.2: Complete Pipeline Script
**File**: `scripts/run_pipeline.sh`
**Estimated Time**: 1 hour

**Pipeline Stages**:
1. DITA → Markdown (DITA-OT)
2. Document processing (Python)
3. Index building (Python)

**Error Handling**:
- Stop on any stage failure
- Clear error messages
- Progress indicators

**Testing**:
```bash
bash scripts/run_pipeline.sh
# Should complete all 3 stages
```

**Deliverables**:
- ✅ End-to-end pipeline working
- ✅ Error handling robust
- ✅ Progress visible

---

## Phase 6: User Interface (Day 10-11)

### Step 6.1: CLI Application
**File**: `app.py`
**Estimated Time**: 3 hours

**Features**:
- Interactive query loop
- Command handling (help, config, exit)
- Source formatting
- Error handling

**Commands**:
- Query input
- `help` - Show help
- `config` - Show settings
- `exit` - Quit

**Testing**:
```bash
python app.py
# Test various queries
# Test commands
# Test error cases
```

**Deliverables**:
- ✅ CLI working
- ✅ Commands functional
- ✅ User-friendly output

---

### Step 6.2: Web UI (Optional)
**File**: `app_web.py`
**Estimated Time**: 4 hours

**Framework Options**:
- Streamlit (easier, faster)
- Gradio (ML-focused)

**Features**:
- Query input box
- Streaming response
- Source display
- Chat history

**Implementation** (Streamlit):
```python
import streamlit as st
from src.rag_system import DITARAGSystem

st.title("DITA RAG System")
query = st.text_input("Ask a question:")

if query:
    result = rag.query(query)
    st.write(result["answer"])
    st.write("Sources:", result["sources"])
```

**Deliverables**:
- ✅ Web interface working
- ✅ Responsive design
- ✅ Deployed locally

---

## Phase 7: Testing & Optimization (Day 12-14)

### Step 7.1: Unit Tests
**Estimated Time**: 4 hours

**Test Coverage**:
- Configuration loading
- Document processing
- Index building
- RAG querying

**Framework**: pytest

```python
# tests/test_document_processor.py
def test_frontmatter_extraction():
    processor = DITADocumentProcessor(...)
    metadata, body = processor.extract_frontmatter(sample)
    assert metadata["title"] == "Expected Title"
```

**Deliverables**:
- ✅ Test suite created
- ✅ Core functionality tested
- ✅ Tests passing

---

### Step 7.2: Integration Testing
**Estimated Time**: 3 hours

**Test Scenarios**:
1. End-to-end pipeline
2. Query accuracy
3. Source retrieval
4. Error handling

**Test Data**:
- Sample DITA documents
- Known Q&A pairs
- Edge cases

**Deliverables**:
- ✅ Integration tests passing
- ✅ Edge cases handled
- ✅ Performance benchmarked

---

### Step 7.3: Performance Optimization
**Estimated Time**: 4 hours

**Optimization Areas**:

1. **Chunking Strategy**
   - Experiment with chunk sizes
   - Test different splitting methods
   - Measure retrieval quality

2. **Retrieval Tuning**
   - Adjust `RETRIEVAL_K`
   - Test hybrid retrieval (vector + keyword)
   - Optimize metadata filtering

3. **LLM Configuration**
   - Tune temperature
   - Adjust max tokens
   - Test different prompts

4. **Caching**
   - Cache embeddings
   - Cache frequent queries
   - Optimize vector search

**Metrics to Track**:
- Query latency
- Answer quality (manual review)
- Retrieval precision
- Token usage

**Deliverables**:
- ✅ Optimal parameters identified
- ✅ Performance improved
- ✅ Metrics documented

---

## Phase 8: Documentation (Day 15)

### Step 8.1: User Documentation
**Estimated Time**: 2 hours

**Documents to Create**:
- README.md (done)
- INSTALLATION.md
- USAGE.md
- TROUBLESHOOTING.md

**Deliverables**:
- ✅ Complete user docs
- ✅ Examples included
- ✅ Troubleshooting guide

---

### Step 8.2: Technical Documentation
**Estimated Time**: 2 hours

**Documents**:
- Architecture overview
- API documentation
- Configuration reference
- Development guide

**Tools**: Sphinx or MkDocs

**Deliverables**:
- ✅ Technical docs complete
- ✅ Code documented
- ✅ Architecture explained

---

## Phase 9: Deployment (Day 16-18)

### Step 9.1: Production Data Processing
**Estimated Time**: Varies by data size

**Steps**:
1. Prepare full DITA source
2. Run complete pipeline
3. Validate index quality
4. Benchmark performance

**Data Volume Guide**:
- 100 topics: ~10 minutes
- 500 topics: ~30 minutes
- 1000 topics: ~1 hour
- 5000 topics: ~4 hours

**Deliverables**:
- ✅ Production index built
- ✅ Quality validated
- ✅ Performance acceptable

---

### Step 9.2: Deployment Setup
**Estimated Time**: 2 hours

**Options**:

1. **Local Development**
   - Run on developer machines
   - Simple `python app.py`

2. **Server Deployment**
   - Docker container
   - Systemd service
   - Nginx reverse proxy (for web UI)

3. **Cloud Deployment**
   - AWS/GCP/Azure VM
   - GPU instances for acceleration
   - Load balancing (if needed)

**Deliverables**:
- ✅ Deployment strategy chosen
- ✅ Service configured
- ✅ Accessible to users

---

## Phase 10: Maintenance (Ongoing)

### Step 10.1: Update Process
**Frequency**: As DITA content changes

**Workflow**:
```bash
# Update DITA source
cd dita-source
git pull

# Rebuild index
bash scripts/run_pipeline.sh

# Restart service (if applicable)
systemctl restart dita-rag
```

**Deliverables**:
- ✅ Update process documented
- ✅ Automated if possible

---

### Step 10.2: Monitoring
**Ongoing**

**Metrics to Track**:
- Query volume
- Query latency
- Answer quality feedback
- Error rates
- Resource usage

**Tools**:
- Application logs
- Usage analytics
- User feedback forms

**Deliverables**:
- ✅ Monitoring in place
- ✅ Alerts configured
- ✅ Feedback loop established

---

## 📊 Development Timeline Summary

| Phase | Duration | Key Deliverables |
|-------|----------|------------------|
| 1. Environment Setup | 1 day | Python env, config, DITA-OT |
| 2. DITA-OT Setup | 1 day | Transformation working |
| 3. Core Modules | 3 days | Document processor, indexer, RAG |
| 4. Model Setup | 2 days | LLM downloaded and working |
| 5. Pipeline | 2 days | End-to-end automation |
| 6. UI | 2 days | CLI and optional web UI |
| 7. Testing | 3 days | Tests, optimization |
| 8. Documentation | 1 day | User and technical docs |
| 9. Deployment | 3 days | Production setup |
| 10. Maintenance | Ongoing | Updates and monitoring |
| **Total** | **18 days** | **Full system operational** |

---

## 🎯 Milestones

### Milestone 1: MVP (Week 1)
- ✅ Environment setup
- ✅ DITA transformation working
- ✅ Basic RAG system functional
- ✅ Can answer simple queries

### Milestone 2: Production Ready (Week 2)
- ✅ Complete pipeline automated
- ✅ UI available (CLI minimum)
- ✅ Performance optimized
- ✅ Documentation complete

### Milestone 3: Deployed (Week 3)
- ✅ Production data indexed
- ✅ System deployed and accessible
- ✅ Monitoring in place
- ✅ User training completed

---

## 🚦 Critical Path Items

**Must Have**:
1. DITA-OT working transformation
2. Document processing and chunking
3. Vector index built successfully
4. LLM model downloaded and working
5. RAG query returning results

**Nice to Have**:
- Web UI
- Advanced monitoring
- Automated reindexing
- GPU acceleration
- Fine-tuned prompts

---

## 💡 Tips for Success

1. **Start Small**: Begin with 50-100 DITA topics for testing
2. **Iterate Quickly**: MVP first, optimize later
3. **Test Early**: Validate each component before integration
4. **Monitor Quality**: Manually review answers during development
5. **Document Issues**: Keep track of problems and solutions
6. **Version Control**: Commit frequently, use branches
7. **Backup Data**: Index building takes time, back it up!

---

## 🐛 Common Pitfalls

1. **Insufficient RAM**: LLM needs 8GB minimum
2. **Poor Chunking**: Chunks too large/small affect quality
3. **Bad Prompts**: Poorly designed prompts = bad answers
4. **No Validation**: Always validate DITA transformation output
5. **Ignoring Metadata**: Rich metadata improves retrieval
6. **Skipping Tests**: Test each component thoroughly

---

## 📚 Learning Resources

- **LangChain**: https://python.langchain.com/docs/
- **ChromaDB**: https://docs.trychroma.com/
- **llama.cpp**: https://github.com/ggerganov/llama.cpp
- **DITA-OT**: https://www.dita-ot.org/
- **Sentence Transformers**: https://www.sbert.net/

---

## ✅ Pre-Launch Checklist

Before going live, verify:

- [ ] All dependencies installed
- [ ] Configuration validated
- [ ] DITA transformation working
- [ ] Full pipeline tested end-to-end
- [ ] LLM responding correctly
- [ ] Retrieval quality acceptable
- [ ] Performance benchmarked
- [ ] Error handling robust
- [ ] Documentation complete
- [ ] User training planned
- [ ] Backup/restore tested
- [ ] Monitoring configured

---

## 🎉 Next Steps

Once complete, consider:

1. **Advanced Features**
   - Multi-turn conversations
   - Query reformulation
   - Hybrid retrieval (vector + BM25)
   - Answer caching

2. **Scalability**
   - Distributed vector store
   - Load balancing
   - API rate limiting

3. **Quality Improvements**
   - Fine-tune embedding model
   - Custom prompt engineering
   - User feedback integration
   - A/B testing different models

---

**Good luck with your DITA RAG system development! 🚀**
