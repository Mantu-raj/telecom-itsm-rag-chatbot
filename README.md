# 📡 Telecom ITSM RAG Chatbot

A Streamlit-based Retrieval-Augmented Generation (RAG) chatbot for the **Telecom ITSM** domain (*NexaTel Communications SOP-ITSM-2026*).

- **Embeddings:** OpenAI `text-embedding-3-small`
- **Vector Store:** FAISS (`IndexFlatIP` with L2-normalized vectors)
- **LLM:** DeepSeek `deepseek-chat`
- **Grounding Verification:** Includes a **Source Document (3 Pages)** viewer tab and expandable **Retrieved Context** citations under every answer.

## Local Setup

1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure API keys (choose one):
   - Create `.env` in the project root with:
     ```env
     OPENAI_API_KEY=sk-...
     DEEPSEEK_API_KEY=sk-...
     ```
   - Or copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in your keys.
   - Or enter them directly in the Streamlit sidebar at runtime.
4. Run the app:
   ```bash
   streamlit run app.py
   ```

## Deploying to Streamlit Community Cloud

1. Push this repository to **GitHub** (ensure `.env` and `.streamlit/secrets.toml` are NOT committed — `.gitignore` already excludes them).
2. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
3. Click **Create app** -> select your repository, branch (`main`), and main file path (`app.py`).
4. Open **Advanced settings -> Secrets** (or **App settings -> Secrets** after creation) and paste:
   ```toml
   OPENAI_API_KEY = "sk-your-openai-key"
   DEEPSEEK_API_KEY = "sk-your-deepseek-key"
   ```
5. Click **Deploy!**
