"""
Streamlit Web Interface for DITA RAG System
Simple, user-friendly interface for querying documentation
"""

import os
# Disable ChromaDB telemetry
os.environ['ANONYMIZED_TELEMETRY'] = 'False'

import streamlit as st
import sys
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from rag_system import DITARAGSystem
from config import Config


# Page configuration
st.set_page_config(
    page_title="DITA Documentation Assistant",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .source-box {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 0.5rem;
    }
    .metric-card {
        background-color: #ffffff;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #e0e0e0;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_rag_system():
    """Load RAG system (cached for performance)"""
    return DITARAGSystem(
        model_path=str(Config.LLM_MODEL_PATH),
        chroma_db_path=str(Config.CHROMA_DB_PATH),
        embedding_model=Config.EMBEDDING_MODEL,
        n_ctx=Config.N_CTX,
        n_gpu_layers=Config.N_GPU_LAYERS,
        temperature=Config.TEMPERATURE,
        max_tokens=Config.MAX_TOKENS,
        retrieval_k=Config.RETRIEVAL_K
    )


def main():
    """Main Streamlit application"""

    # Header
    st.markdown('<h1 class="main-header">📚 DITA Documentation Assistant</h1>',
                unsafe_allow_html=True)
    st.markdown("---")

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")

        # Statistics
        st.subheader("📊 System Status")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Indexed Chunks", "147")
            st.metric("Documents", "105")
        with col2:
            st.metric("Language", "FR/EN")
            st.metric("Model", "Phi-3 Mini")

        st.markdown("---")

        # Quick questions
        st.subheader("💡 Questions Rapides")

        quick_questions_fr = [
            "Qu'est-ce que XML ?",
            "Qu'est-ce que DITA ?",
            "Comment créer un topic DITA ?",
            "Comment valider un fichier XML ?",
            "Qu'est-ce qu'une DITA map ?"
        ]

        quick_questions_en = [
            "What is XML?",
            "What is DITA?",
            "How to create a DITA topic?",
            "How to validate XML?",
            "What is a DITA map?"
        ]

        lang_tab = st.radio("Langue", ["Français", "English"], horizontal=True)

        questions = quick_questions_fr if lang_tab == "Français" else quick_questions_en

        for q in questions:
            if st.button(q, key=f"quick_{q}", use_container_width=True):
                st.session_state.question = q

    # Initialize session state
    if 'history' not in st.session_state:
        st.session_state.history = []
    if 'question' not in st.session_state:
        st.session_state.question = ""

    # Load RAG system
    with st.spinner("🔄 Chargement du système RAG..."):
        rag = load_rag_system()

    # Main content area
    col1, col2 = st.columns([2, 1])

    with col1:
        # Question input
        question = st.text_input(
            "🔍 Posez votre question :",
            value=st.session_state.question,
            placeholder="Ex: Qu'est-ce que XML ? / What is DITA?",
            key="question_input"
        )

        # Search button
        search_button = st.button("🚀 Rechercher", type="primary", use_container_width=True)

        if search_button and question:
            with st.spinner("⏳ Recherche en cours..."):
                start_time = datetime.now()

                try:
                    # Query RAG system
                    result = rag.query(question)

                    end_time = datetime.now()
                    elapsed = (end_time - start_time).total_seconds()

                    # Add to history
                    st.session_state.history.append({
                        'question': question,
                        'answer': result['answer'],
                        'sources': result['sources'],
                        'timestamp': datetime.now(),
                        'elapsed': elapsed
                    })

                    # Clear question input
                    st.session_state.question = ""

                except Exception as e:
                    st.error(f"❌ Erreur : {str(e)}")

        # Display latest result
        if st.session_state.history:
            latest = st.session_state.history[-1]

            st.markdown("---")
            st.subheader("💬 Réponse")

            # Display answer in a nice box
            st.info(latest['answer'])

            # Display metrics
            col_m1, col_m2, col_m3 = st.columns(3)
            with col_m1:
                st.metric("⏱️ Temps", f"{latest['elapsed']:.2f}s")
            with col_m2:
                st.metric("📄 Sources", len(latest['sources']))
            with col_m3:
                st.metric("📊 Tokens", "~200")

            # Display sources
            st.markdown("---")
            st.subheader("📚 Sources")

            for i, source in enumerate(latest['sources'], 1):
                with st.expander(f"📄 Source {i}: {source['metadata'].get('title', 'N/A')}"):
                    st.markdown(f"**Fichier:** `{source['metadata'].get('source_file', 'N/A')}`")
                    st.markdown(f"**Type:** {source['metadata'].get('type', 'N/A')}")
                    st.markdown("**Extrait:**")
                    st.text(source['content'][:300] + "...")

    with col2:
        # History sidebar
        st.subheader("📜 Historique")

        if st.session_state.history:
            for i, item in enumerate(reversed(st.session_state.history[-5:])):
                with st.container():
                    st.markdown(f"**Q{len(st.session_state.history)-i}:** {item['question'][:50]}...")
                    st.caption(f"🕐 {item['timestamp'].strftime('%H:%M:%S')}")
                    if st.button("🔄 Relancer", key=f"replay_{i}"):
                        st.session_state.question = item['question']
                        st.rerun()
                    st.markdown("---")

            # Clear history button
            if st.button("🗑️ Effacer l'historique", use_container_width=True):
                st.session_state.history = []
                st.rerun()
        else:
            st.info("Aucune question posée pour le moment")

    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666;'>
        <p>🤖 Propulsé par Phi-3 Mini | 📊 147 chunks indexés | 🔍 RAG avec ChromaDB</p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
