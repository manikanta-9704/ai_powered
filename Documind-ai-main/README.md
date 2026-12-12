# DocuMind – Intelligent Document Question Answering System

DocuMind is an end-to-end, production-style Retrieval-Augmented Generation (RAG) web application for uploading PDF documents and interacting with them through natural language conversations, grounded source citations, multi-document comparison, and AI summarization.

---

## Project Overview

DocuMind bridges local semantic search and OpenAI language generation:
1. Users upload single or multiple PDF documents via drag-and-drop or file picker.
2. Backend validates file extensions, sizes, and `%PDF-` magic headers safely.
3. Text is extracted page-by-page using **PyMuPDF** (fast primary engine) and **PDFPlumber** (fallback for sparse pages and structured tables), cleaned, and split using LangChain's **RecursiveCharacterTextSplitter** with full page/document metadata.
4. **HuggingFace Sentence Transformers** (`sentence-transformers/all-MiniLM-L6-v2`) generates normalized dense embeddings stored persistently in **FAISS** (`data/faiss_index/`), while document metadata, text chunks, conversation sessions, and chat history are persisted in **SQLite** via **SQLAlchemy**.
5. Follow-up questions are contextualized using conversation history, embedded, matched against FAISS (`top-k` configurable), and passed to the **OpenAI API** with strict grounding instructions to prevent hallucinations and cite exact filenames and page numbers.

---

## Key Features

### Core Capabilities
- **Modern SaaS Dashboard**: Responsive 3-column ChatGPT-inspired interface (Left Navigation & Chat History Sidebar, Main Upload/Chat Workspace, Right Document & Retrieval Inspector Panel).
- **Multi-PDF Upload & Validation**: Drag-and-drop or picker upload with progress bar, `.pdf` + `%PDF-` signature validation, size limits, processing status tracking, and safe deletion.
- **Page-Preserving PDF Extraction**: PyMuPDF + PDFPlumber hybrid extraction preserving page numbers and document metadata, with graceful handling of blank or corrupted PDFs.
- **Configurable Text Chunking**: `RecursiveCharacterTextSplitter` supporting preset experiments (`500 / 800 / 1000` chunk sizes and `100 / 150 / 200` overlaps).
- **Local Semantic Embeddings & FAISS Store**: Fast HuggingFace SentenceTransformer vector generation and persistent disk-backed FAISS index with document-level deletion and filtering.
- **Grounded LLM Q&A with Citations**: Strict anti-hallucination prompting, out-of-scope admission, ambiguous query handling, and clickable `[Document, p. X]` citations.
- **Conversational Memory**: Multi-session SQLite chat persistence, follow-up query contextualization, session switching, and conversation clearing.

### Advanced Features
1. **Multiple Document Comparison**: Balanced per-document FAISS retrieval and structured side-by-side Markdown comparison matrix (`POST /api/documents/compare`).
2. **Document Summarization**: Executive, bullet-point, and detailed summaries cached per style in SQLite (`POST /api/documents/{id}/summarize`).
3. **Conversation History Persistence**: Full session and turn storage across restarts.
4. **Source Citations with Page Numbers**: Interactive citation pills and chunk inspector showing relevance percentages and retrieved text snippets.
5. **Context-Aware Follow-Up Questions**: History-aware standalone query rewriting before vector retrieval.
6. **Document-Specific Chat**: Scope conversations to one or multiple selected PDFs.
7. **Document Search**: Hybrid semantic (FAISS) + keyword (SQLite) search across filenames and chunk content (`GET /api/documents/search`).
8. **Configurable Chunking & Re-Indexing**: Re-chunk and re-index existing documents live with new chunk sizes/overlaps (`POST /api/documents/{id}/reindex`).
9. **Configurable Retrieval Top-K & Temperature**: Tune retrieval depth (`1–12`) and temperature in the UI.
10. **Security & Redacted Logging**: Strict file validation, path-traversal protection, environment-based secrets, and regex log redaction for API keys.

---

## Technology Stack

- **Backend**: Python 3.11, FastAPI, Uvicorn, SQLAlchemy, SQLite, Pydantic Settings
- **RAG & AI**: LangChain, OpenAI API, HuggingFace Sentence Transformers (`all-MiniLM-L6-v2`), FAISS (`faiss-cpu`)
- **PDF Processing**: PyMuPDF (`fitz`), PDFPlumber, `RecursiveCharacterTextSplitter`
- **Frontend**: React.js, Vite, Tailwind CSS, Axios, Lucide Icons, `react-markdown` + `remark-gfm`
- **Testing**: Pytest, FastAPI TestClient, Vitest, React Testing Library

---

## Architecture Diagram

```mermaid
flowchart TB
    User["User (React + Tailwind Dashboard)"] -->|PDF Upload| API["FastAPI REST API (/api)"]
    User -->|Chat / Compare / Search| API

    subgraph Ingestion["Document Ingestion & Indexing Pipeline"]
        API --> Validate["File Validation (.pdf + %PDF- + Size)"]
        Validate --> Extract["PDF Extractor (PyMuPDF + PDFPlumber)"]
        Extract --> Clean["Text Cleaner (NFKC, Hyphens, Whitespace)"]
        Clean --> Split["RecursiveCharacterTextSplitter (500/800/1000)"]
        Split --> Embed["HuggingFace SentenceTransformer (all-MiniLM-L6-v2)"]
        Embed --> FAISS[("FAISS Vector Index (data/faiss_index)")]
        Split --> SQLite[("SQLite + SQLAlchemy (data/documind.db)")]
    end

    subgraph Query["Conversational RAG Query Pipeline"]
        API --> History["Load Session History (SQLite)"]
        History --> Rewrite["Query Contextualization (Follow-ups)"]
        Rewrite --> QEmbed["Query Embedding"]
        QEmbed --> Search["FAISS Similarity Search (Top-K / Filtered)"]
        FAISS --> Search
        Search --> Prompt["Grounded Prompt + Context + Citations"]
        Prompt --> OpenAI["OpenAI Chat API"]
        OpenAI --> Answer["Cited Answer + Source Chunks"]
        Answer --> SQLite
        Answer --> User
    end
```

---

## Project Structure

```text
Doucmind/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entrypoint, CORS, lifespan & exception handlers
│   │   ├── config.py            # Environment settings (Pydantic Settings)
│   │   ├── database.py          # SQLAlchemy engine, session factory & init_db
│   │   ├── models/              # Document, DocumentChunk, ChatSession, ChatMessage ORM models
│   │   ├── schemas/             # Request/response Pydantic schemas
│   │   ├── routes/              # REST endpoints: /health, /settings, /documents, /chat
│   │   ├── services/            # DocumentService, ChatService, LLMService
│   │   ├── rag/                 # PDF extractor, text cleaner, chunker, embeddings, FAISS, prompts
│   │   └── utils/               # File security validation, exception types, redacted logging
│   ├── tests/                   # Pytest unit & integration tests
│   ├── pytest.ini
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/          # Sidebar, Header, UploadZone, WelcomeScreen, ChatInterface, RightPanel, Modals
│   │   ├── pages/               # DashboardPage
│   │   ├── services/            # Axios API client
│   │   ├── hooks/               # useDocuMind state hook
│   │   ├── __tests__/           # Vitest + Testing Library tests
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   ├── vite.config.js
│   └── index.html
├── data/
│   ├── uploads/                 # Stored PDF files (UUID-prefixed safe filenames)
│   └── faiss_index/             # Persistent FAISS vector index files
├── README.md
└── .gitignore
```

---

## Installation Instructions

### Prerequisites
- Python **3.11+**
- Node.js **18+** (tested with Node 24) and npm
- An **OpenAI API Key** (for LLM chat, comparison, and summarization)

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell)**:
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux**:
  ```bash
  source .venv/bin/activate
  ```

Install Python dependencies:
```bash
pip install -r requirements.txt
```

### 2. Environment Configuration

Copy `.env.example` to `.env` inside `backend/`:
```bash
cp .env.example .env
```

Edit `backend/.env` and set your OpenAI API key:
```env
OPENAI_API_KEY=sk-your-real-openai-api-key
OPENAI_MODEL=gpt-4o-mini
OPENAI_TEMPERATURE=0.2
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
DEFAULT_CHUNK_SIZE=800
DEFAULT_CHUNK_OVERLAP=150
DEFAULT_TOP_K=4
```

> **Security Note**: Never commit `backend/.env` or hardcode API keys in source code. DocuMind reads `OPENAI_API_KEY` solely from environment variables and redacts keys from logs.

### 3. Frontend Setup

```bash
cd frontend
npm install
```

---

## Running the Application Locally

### Start the Backend Server
From `backend/` (with virtual environment activated):
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
- API Root: `http://127.0.0.1:8000/api/health`
- Interactive Swagger Docs: `http://127.0.0.1:8000/docs`

### Start the Frontend Dev Server
From `frontend/`:
```bash
npm run dev
```
- Dashboard URL: `http://localhost:5173` (Vite proxies `/api` requests automatically to `http://127.0.0.1:8000`).

---

## API Documentation

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | System health, DB check, FAISS vector count, and LLM key status |
| `GET` | `/api/settings` | Non-sensitive default chunking, retrieval, and model settings |
| `POST` | `/api/documents/upload` | Upload one or more PDF files (`files` or `file`), extract, chunk, and index |
| `GET` | `/api/documents` | List uploaded documents (optional `?search=` filter) |
| `GET` | `/api/documents/{id}` | Get document metadata and sample indexed chunks |
| `DELETE` | `/api/documents/{id}` | Remove document from SQLite, FAISS index, and disk storage |
| `POST` | `/api/documents/{id}/reindex` | Re-chunk and re-index a PDF with custom `chunk_size` / `chunk_overlap` |
| `POST` | `/api/documents/{id}/summarize` | Generate or retrieve cached AI summary (`executive`, `bullet_points`, `detailed`) |
| `POST` | `/api/documents/compare` | Compare 2+ documents with balanced multi-document retrieval |
| `GET` | `/api/documents/search?q=...` | Search filenames and semantic/keyword chunks |
| `POST` | `/api/chat` | Ask a question with conversational memory, optional `document_ids`, and `top_k` |
| `GET` | `/api/chat/sessions` | List saved conversation sessions |
| `GET` | `/api/chat/history/{session_id}` | Fetch conversation history and citations for a session |
| `DELETE` | `/api/chat/history/{session_id}` | Clear/delete a conversation session |

---

## Testing Instructions

### Backend Tests (Pytest)
From `backend/` (with `.venv` activated):
```bash
pytest
```
Covers PDF extraction (PyMuPDF & PDFPlumber), empty/corrupted PDFs, invalid upload rejection, chunk size/overlap experiments (`500/800/1000` & `100/150/200`), SentenceTransformer embeddings, FAISS persistence/filtering/deletion, RAG Q&A citations, follow-up contextualization, ambiguous/out-of-scope queries, missing API key handling, and security checks.

### Chunking Experiment Results
Run `python scripts/chunking_experiment.py` inside `backend/` to compare chunk size and overlap presets:

| Chunk Size | Overlap | Chunks | Avg Chars | Min | Max |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 500 | 100 | 40 | 386.8 | 225 | 454 |
| 500 | 150 | 40 | 392.0 | 225 | 480 |
| 500 | 200 | 48 | 389.5 | 225 | 454 |
| **800 (default)** | **150 (default)** | **24** | **578.7** | **225** | **782** |
| 800 | 200 | 24 | 680.0 | 580 | 731 |
| 1000 | 100 / 150 / 200 | 16 | 868.0 | 804 | 932 |

`800` characters with `150` overlap is configured as the balanced default—avoiding excessive fragmentation (`500`) while retaining tighter semantic focus per vector than `1000`.

### Frontend Tests & Production Build
From `frontend/`:
```bash
npm test
npm run build
```

---

## Example Questions to Ask DocuMind

- *"What are the main findings and conclusions in `report.pdf`?"*
- *"List all deadlines, budgets, and key milestones mentioned across the uploaded documents."*
- *"What does Section 3 say about compliance requirements?"*
- *(Follow-up)* *"What are its primary risks or exceptions?"*
- *(Document-scoped)* *"Summarize the SLA uptime guarantees in `vendor_alpha.pdf`."*
- *(Multi-document compare)* *"Compare pricing, support tiers, and termination clauses between `vendor_alpha.pdf` and `vendor_beta.pdf`."*

---

## Screenshots

> Add screenshots of your local dashboard session before sharing or presenting:
> - **Workspace & Drag-and-Drop Upload**: `docs/screenshots/welcome-upload.png`
> - **Grounded Chat with Page Citations & Right Inspector**: `docs/screenshots/chat-citations.png`
> - **Document Library, Re-indexing & Multi-Doc Comparison**: `docs/screenshots/documents-compare.png`
