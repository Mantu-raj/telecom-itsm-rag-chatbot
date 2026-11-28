"""
Streamlit RAG Chatbot for Telecom ITSM
- Embeddings: OpenAI (text-embedding-3-small)
- Vector Store: FAISS (in-memory, cached)
- LLM: DeepSeek (deepseek-chat)
- Grounding Verification: Built-in 3-Page Document Viewer + Retrieved Chunk Citations
"""

import os
from typing import Optional

import streamlit as st
from dotenv import load_dotenv

from document_data import DOCUMENT_TITLE, TELECOM_ITSM_PAGES
from rag_engine import (
    DEEPSEEK_MODEL,
    EMBEDDING_MODEL,
    TelecomFAISSIndex,
    chunk_document_pages,
    generate_grounded_answer,
)

# Load local .env if present (ignored in Streamlit Cloud where st.secrets is used)
load_dotenv()

st.set_page_config(
    page_title="Telecom ITSM RAG Chatbot",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)


def get_secret(key_name: str) -> str:
    """
    Resolve secret in priority order:
    1. st.secrets (Streamlit Cloud / .streamlit/secrets.toml)
    2. Environment variable (.env or OS env)
    3. Session state manual input (sidebar fallback)
    """
    try:
        if key_name in st.secrets and st.secrets[key_name]:
            return str(st.secrets[key_name]).strip()
    except Exception:
        # st.secrets raises if no secrets.toml exists locally
        pass

    env_val = os.getenv(key_name, "").strip()
    if env_val:
        return env_val

    return st.session_state.get(f"manual_{key_name}", "").strip()


@st.cache_resource(show_spinner="Indexing 3-page Telecom ITSM document into FAISS...")
def build_faiss_index(openai_api_key: str) -> TelecomFAISSIndex:
    """Cache the FAISS index across reruns for a given OpenAI API key."""
    return TelecomFAISSIndex(openai_api_key=openai_api_key)


SAMPLE_QUESTIONS = [
    "What are the MTTR and update cadence for a P1 vs P2 incident?",
    "When does the Telecom CAB meet and how far in advance must RFCs be submitted?",
    "What triggers an automatic Problem/RCA record, and what are the RCA deadlines?",
    "How does AIOps handle transient alarms that self-clear?",
    "What is the workaround in KEDB-2026-014 for the 5G UPF memory leak?",
    "What happens to SLA credits if a breach is caused by an unapproved change?",
    "What is NexaTel's policy for employee PTO and travel reimbursement?",  # Out-of-scope test!
]


def render_sidebar() -> tuple[str, str, int, float]:
    with st.sidebar:
        st.title("📡 Telecom ITSM RAG")
        st.caption(
            f"**Embeddings:** `{EMBEDDING_MODEL}`  \n"
            f"**LLM:** `{DEEPSEEK_MODEL}`  \n"
            f"**Vector DB:** `FAISS (IndexFlatIP)`"
        )

        st.divider()
        st.subheader("🔑 API Keys")

        # Check secrets/env first
        openai_from_config = ""
        deepseek_from_config = ""
        try:
            if "OPENAI_API_KEY" in st.secrets and st.secrets["OPENAI_API_KEY"]:
                openai_from_config = str(st.secrets["OPENAI_API_KEY"]).strip()
        except Exception:
            pass
        if not openai_from_config:
            openai_from_config = os.getenv("OPENAI_API_KEY", "").strip()

        try:
            if "DEEPSEEK_API_KEY" in st.secrets and st.secrets["DEEPSEEK_API_KEY"]:
                deepseek_from_config = str(st.secrets["DEEPSEEK_API_KEY"]).strip()
        except Exception:
            pass
        if not deepseek_from_config:
            deepseek_from_config = os.getenv("DEEPSEEK_API_KEY", "").strip()

        # If keys are found in config, show green status; otherwise show BOTH inputs
        if openai_from_config and deepseek_from_config:
            st.success("OPENAI_API_KEY: Configured", icon="✅")
            st.success("DEEPSEEK_API_KEY: Configured", icon="✅")
            openai_key = openai_from_config
            deepseek_key = deepseek_from_config
        else:
            # Always render both inputs together so neither disappears on rerun
            if openai_from_config:
                st.success("OPENAI_API_KEY: Configured", icon="✅")
            else:
                st.text_input(
                    "OpenAI API Key (for embeddings)",
                    type="password",
                    key="manual_OPENAI_API_KEY",
                    placeholder="sk-...",
                )

            if deepseek_from_config:
                st.success("DEEPSEEK_API_KEY: Configured", icon="✅")
            else:
                st.text_input(
                    "DeepSeek API Key (for deepseek-chat)",
                    type="password",
                    key="manual_DEEPSEEK_API_KEY",
                    placeholder="sk-...",
                )

            openai_key = openai_from_config or st.session_state.get("manual_OPENAI_API_KEY", "").strip()
            deepseek_key = deepseek_from_config or st.session_state.get("manual_DEEPSEEK_API_KEY", "").strip()

        st.divider()
        st.subheader("⚙️ Retrieval Settings")
        top_k = st.slider(
            "Top-K Chunks to Retrieve",
            min_value=1,
            max_value=8,
            value=4,
            help="Number of document chunks retrieved from FAISS per question.",
        )
        temperature = st.slider(
            "LLM Temperature",
            min_value=0.0,
            max_value=0.7,
            value=0.1,
            step=0.05,
            help="Lower temperature keeps answers strictly factual and grounded.",
        )

        if st.button("🔄 Rebuild FAISS Index", use_container_width=True):
            build_faiss_index.clear()
            st.toast("FAISS index cache cleared. It will rebuild on next query.")

        st.divider()
        st.subheader("💡 Try Sample Questions")
        for idx, q in enumerate(SAMPLE_QUESTIONS):
            label = f"🧪 Out-of-scope test: {q[:38]}..." if idx == len(SAMPLE_QUESTIONS) - 1 else q
            if st.button(label, key=f"sample_q_{idx}", use_container_width=True):
                st.session_state["pending_question"] = q

        if st.button("🗑️ Clear Chat History", use_container_width=True):
            st.session_state["messages"] = []
            st.rerun()

    return openai_key, deepseek_key, top_k, temperature


def render_document_viewer():
    st.subheader(DOCUMENT_TITLE)
    st.info(
        "Inspect the complete hardcoded 3-page Telecom ITSM document below to verify "
        "that every chatbot answer is strictly grounded in the source text.",
        icon="📄",
    )

    chunks = chunk_document_pages()
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Pages", len(TELECOM_ITSM_PAGES))
    col2.metric("Indexed FAISS Chunks", len(chunks))
    total_words = sum(len(p["content"].split()) for p in TELECOM_ITSM_PAGES)
    col3.metric("Total Words", total_words)

    page_filter = st.radio(
        "Filter View",
        options=["All Pages (1–3)", "Page 1", "Page 2", "Page 3"],
        horizontal=True,
    )

    for page_obj in TELECOM_ITSM_PAGES:
        p_num = page_obj["page"]
        if page_filter != "All Pages (1–3)" and page_filter != f"Page {p_num}":
            continue
        with st.container(border=True):
            st.caption(f"📄 **{page_obj['title']}**")
            st.markdown(page_obj["content"])


def render_chat_tab(openai_key: str, deepseek_key: str, top_k: int, temperature: float):
    if "messages" not in st.session_state:
        st.session_state["messages"] = []

    if not openai_key or not deepseek_key:
        st.warning(
            "Please configure both **OPENAI_API_KEY** and **DEEPSEEK_API_KEY** "
            "in the sidebar (or via `.env` locally / `st.secrets` on Streamlit Cloud) to start chatting.",
            icon="🔑",
        )

    # Display chat history
    for msg in st.session_state["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("sources"):
                with st.expander("🔍 Retrieved Context from FAISS (Verify Grounding)"):
                    for s in msg["sources"]:
                        st.markdown(
                            f"**Page {s['page']} — {s['section']}** "
                            f"(Cosine Similarity: `{s['score']:.3f}`)"
                        )
                        st.code(s["text"], language="markdown")

    # Handle either typed input or clicked sample question
    user_input: Optional[str] = st.chat_input(
        "Ask a question about NexaTel's Telecom ITSM SOP..."
    )
    if not user_input and st.session_state.get("pending_question"):
        user_input = st.session_state.pop("pending_question")

    if user_input:
        if not openai_key or not deepseek_key:
            st.error("Both OPENAI_API_KEY and DEEPSEEK_API_KEY are required.")
            return

        st.session_state["messages"].append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            try:
                index = build_faiss_index(openai_key)
                with st.spinner("Searching FAISS index & querying deepseek-chat..."):
                    results = index.search(user_input, openai_api_key=openai_key, top_k=top_k)
                    answer = generate_grounded_answer(
                        query=user_input,
                        retrieved_chunks=results,
                        deepseek_api_key=deepseek_key,
                        temperature=temperature,
                    )

                st.markdown(answer)

                sources_payload = [
                    {
                        "page": chunk.page,
                        "section": chunk.section,
                        "score": score,
                        "text": chunk.text,
                    }
                    for chunk, score in results
                ]

                with st.expander("🔍 Retrieved Context from FAISS (Verify Grounding)"):
                    for s in sources_payload:
                        st.markdown(
                            f"**Page {s['page']} — {s['section']}** "
                            f"(Cosine Similarity: `{s['score']:.3f}`)"
                        )
                        st.code(s["text"], language="markdown")

                st.session_state["messages"].append(
                    {
                        "role": "assistant",
                        "content": answer,
                        "sources": sources_payload,
                    }
                )
            except Exception as exc:
                st.error(f"Error processing request: {exc}")


def main():
    openai_key, deepseek_key, top_k, temperature = render_sidebar()

    st.title("📡 Telecom ITSM RAG Chatbot")
    st.caption(
        "Grounded Q&A over NexaTel Communications' 3-Page Telecom ITSM SOP • "
        "Switch to the **Source Document** tab anytime to verify answers."
    )

    tab_chat, tab_doc = st.tabs(["💬 Ask Questions (RAG Chat)", "📄 Source Document (3 Pages)"])

    with tab_chat:
        render_chat_tab(openai_key, deepseek_key, top_k, temperature)

    with tab_doc:
        render_document_viewer()


if __name__ == "__main__":
    main()
