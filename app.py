"""Simple CLI application for DITA RAG System"""

import os
# Disable ChromaDB telemetry
os.environ['ANONYMIZED_TELEMETRY'] = 'False'

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from rag_system import DITARAGSystem
from config import Config


def print_banner():
    """Print application banner"""
    print("\n" + "="*80)
    print("  ____  ___ _____  _      ____      _    ____   ____            _                 ")
    print(" |  _ \\|_ _|_   _|/ \\    |  _ \\    / \\  / ___| / ___| _   _ ___| |_ ___ _ __ ___  ")
    print(" | | | || |  | | / _ \\   | |_) |  / _ \\| |  _ | |  _ | | | / __| __/ _ \\ '_ ` _ \\ ")
    print(" | |_| || |  | |/ ___ \\  |  _ <  / ___ \\ |_| || |_| || |_| \\__ \\ ||  __/ | | | | |")
    print(" |____/|___| |_/_/   \\_\\ |_| \\_\\/_/   \\_\\____| \\____|_\\__, |___/\\__\\___|_| |_| |_|")
    print("                                                        |___/                       ")
    print("="*80)
    print("  Retrieval-Augmented Generation for DITA Documentation")
    print("="*80 + "\n")


def print_help():
    """Print help message"""
    print("""
Commands:
  - Type your question to query the documentation
  - 'help' - Show this help message
  - 'config' - Show current configuration
  - 'exit' or 'quit' - Exit the application
  - 'clear' - Clear screen
""")


def print_config():
    """Print current configuration"""
    print("\n" + "="*80)
    print("CONFIGURATION")
    print("="*80)
    print(f"LLM Model: {Config.LLM_MODEL_PATH}")
    print(f"Embedding Model: {Config.EMBEDDING_MODEL}")
    print(f"Vector Store: {Config.CHROMA_DB_PATH}")
    print(f"Context Window: {Config.N_CTX}")
    print(f"GPU Layers: {Config.N_GPU_LAYERS}")
    print(f"Temperature: {Config.TEMPERATURE}")
    print(f"Max Tokens: {Config.MAX_TOKENS}")
    print(f"Retrieval K: {Config.RETRIEVAL_K}")
    print("="*80 + "\n")


def format_sources(sources):
    """Format source documents for display"""
    output = "\n" + "="*80 + "\n"
    output += "📚 SOURCES:\n"
    output += "="*80 + "\n"

    for i, source in enumerate(sources, 1):
        metadata = source['metadata']
        output += f"\n[{i}] {metadata.get('section', 'Unknown Section')}\n"
        output += f"    File: {metadata.get('source_file', 'Unknown')}\n"
        output += f"    Type: {metadata.get('type', 'N/A')}\n"

        if 'title' in metadata:
            output += f"    Title: {metadata['title']}\n"

    output += "\n" + "="*80 + "\n"
    return output


def main():
    """Main application entry point"""
    print_banner()

    # Validate configuration
    try:
        Config.validate()
    except ValueError as e:
        print(f"❌ Configuration Error:\n{e}\n")
        print("Please check your .env file and ensure:")
        print("  1. LLM model is downloaded to the models/ directory")
        print("  2. DITA source directory exists")
        print("  3. Vector index has been created (run scripts/run_pipeline.sh)")
        return 1

    # Initialize RAG system
    try:
        print("Initializing RAG system (this may take a moment)...\n")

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

    except Exception as e:
        print(f"❌ Error initializing RAG system:\n{e}\n")
        return 1

    print("\n✅ System ready! Type 'help' for available commands.\n")

    # Interactive loop
    while True:
        try:
            question = input("💬 Ask a question: ").strip()

            if not question:
                continue

            # Handle commands
            if question.lower() in ['exit', 'quit', 'q']:
                print("\n👋 Goodbye!\n")
                break

            elif question.lower() == 'help':
                print_help()
                continue

            elif question.lower() == 'config':
                print_config()
                continue

            elif question.lower() == 'clear':
                import os
                os.system('cls' if os.name == 'nt' else 'clear')
                print_banner()
                continue

            # Query the system (message will be shown by RAG system)
            result = rag.query(question)

            # Display results
            print(format_sources(result["sources"]))

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!\n")
            break

        except Exception as e:
            print(f"\n❌ Error: {e}\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
