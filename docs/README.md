# DITA RAG System - Architecture Documentation

This directory contains PlantUML diagrams documenting the system architecture.

## Diagrams

### 1. Class Diagram (`architecture.puml`)
Detailed class-level view showing:
- All main classes with attributes and methods
- Relationships and dependencies
- External library integrations
- Package organization

### 2. System Overview (`system_overview.puml`)
High-level component diagram showing:
- User interfaces (CLI, Web UI)
- RAG engine components
- Data processing pipeline
- Storage layers
- Configuration management

### 3. Query Sequence (`query_sequence.puml`)
Sequence diagram illustrating:
- Complete query flow from user input to response
- Language detection
- Vector retrieval and re-ranking
- Prompt assembly with few-shot learning
- LLM inference
- Logging and monitoring

## Rendering the Diagrams

### Option 1: Online PlantUML Server
1. Visit https://www.plantuml.com/plantuml/uml/
2. Copy and paste the `.puml` file content
3. View the rendered diagram

### Option 2: PlantUML CLI
```bash
# Install PlantUML (requires Java)
brew install plantuml  # macOS
# or
apt-get install plantuml  # Ubuntu/Debian

# Generate PNG
plantuml docs/architecture.puml
plantuml docs/system_overview.puml
plantuml docs/query_sequence.puml

# Generate SVG (recommended for documentation)
plantuml -tsvg docs/*.puml
```

### Option 3: VS Code Extension
1. Install "PlantUML" extension by jebbs
2. Open any `.puml` file
3. Press `Alt+D` to preview
4. Right-click to export as PNG/SVG

### Option 4: IntelliJ IDEA
1. Install "PlantUML Integration" plugin
2. Open `.puml` file
3. View renders automatically in side panel

## Diagram Conventions

### Colors
- **Yellow**: Configuration
- **Green**: Core RAG System
- **Blue**: Document Processing
- **Pink**: Quality Enhancement
- **Cyan**: Logging & Monitoring
- **Gray**: User Interfaces
- **Wheat**: External Dependencies

### Stereotypes
- `<<singleton>>`: Single instance pattern
- `<<external>>`: Third-party library
- `<<script>>`: Entry point scripts
- `<<function>>`: Standalone functions

### Relationships
- **Solid line with arrow**: Dependency/Uses
- **Diamond**: Composition (owns)
- **Dashed line**: Data flow
- **Note**: Additional context

## Quick Reference

### Key Components

| Component | Purpose | File |
|-----------|---------|------|
| `DITARAGSystem` | Main RAG orchestration | `src/rag_system.py` |
| `ChunkReranker` | Multi-criteria re-ranking | `src/reranker.py` |
| `DITADeduplicator` | Content deduplication | `src/deduplicator.py` |
| `AdvancedPromptTemplates` | Few-shot prompt generation | `src/prompt_templates.py` |
| `RAGLogger` | Structured JSON logging | `src/logger.py` |
| `Config` | Environment configuration | `src/config.py` |

### Data Flow
```
DITA Files → Chunking → Deduplication → Embedding → ChromaDB
                                                        ↓
User Query → Language Detection → Vector Retrieval → Re-ranking
                                                        ↓
                        ← Response ← LLM Inference ← Prompt Assembly
```

## Updating Diagrams

When modifying the codebase:

1. **Adding a new class**: Update `architecture.puml` with class details and relationships
2. **Changing data flow**: Update `system_overview.puml` component connections
3. **Modifying query logic**: Update `query_sequence.puml` with new steps
4. **Re-render**: Generate new images after updates

## Integration with CI/CD

Consider adding diagram generation to your CI pipeline:

```yaml
# .github/workflows/docs.yml
jobs:
  generate-diagrams:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Install PlantUML
        run: sudo apt-get install -y plantuml
      - name: Generate diagrams
        run: plantuml -tsvg docs/*.puml
      - name: Commit diagrams
        run: |
          git add docs/*.svg
          git commit -m "docs: Update architecture diagrams" || exit 0
          git push
```

## Resources

- [PlantUML Official Documentation](https://plantuml.com/)
- [PlantUML Class Diagram Syntax](https://plantuml.com/class-diagram)
- [PlantUML Sequence Diagram Syntax](https://plantuml.com/sequence-diagram)
- [PlantUML Component Diagram Syntax](https://plantuml.com/component-diagram)
