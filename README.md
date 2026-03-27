# Geo Intelligence API

An ETL + RAG pipeline that answers geopolitical and financial queries using live news, Wikipedia, financial data, and a local LLM (Ollama).

---

## What It Does

You send a query like `"What is the economic situation of India?"` and the pipeline:

1. Detects the country from the query
2. Routes to the appropriate pipeline (full ETL or RAG-only)
3. Fetches live news (TheNewsAPI) + Wikipedia + financial data (World Bank + yfinance)
4. Transforms, correlates, and indexes the data into ChromaDB
5. Runs RAG similarity search to pull the most relevant chunks
6. Sends everything to a local LLM (Ollama) and returns a structured geopolitical + financial analysis

---
   
## Architecture

```
Request
  └─► Controller Agent
        ├─► (unsupported query)  ──► Unsupported Handler  ──► Response
        ├─► (general query)      ──► General Handler      ──► Response
        ├─► (rag_only route)     ──► Vector + RAG Node    ──► Orchestrator Agent  ──► Response
        └─► (full_pipeline)      ──► Extractor Agent
                                       └─► Transform Agent
                                             └─► Correlation Agent
                                                   └─► Vector + RAG Node
                                                         └─► Orchestrator Agent  ──► Response
```

### Routing Logic

| Route | When |
|-------|------|
| `full_pipeline` | DB is empty or `is_latest=true` |
| `rag_only` | DB is fresh (loaded within 24h) |
| `general` | No country detected but DB has data |
| `unsupported` | Harmful or out-of-scope query |

### Agents / Nodes

| Node | File | Role |
|------|------|------|
| Controller | `agents/controller_agent.py` | Detects country, query type, routes |
| General Handler | `agents/controller_agent.py` | Answers non-geo queries via LLM |
| Unsupported Handler | `agents/controller_agent.py` | Rejects blocked queries |
| Extractor | `agents/extractor_agent.py` | Fetches news + Wikipedia + financial data (with cache) |
| Transform | `agents/transform_agent.py` | Cleans and structures raw data |
| Correlation | `agents/correlation_agent.py` | Detects trend from news |
| Vector + RAG | `tools/vector_tools.py` | ChromaDB indexing + top-K retrieval |
| Orchestrator | `agents/orchestrator_agent.py` | Final LLM call → structured Pydantic output |

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check + DB chunk count |
| GET | `/status` | DB freshness + last updated timestamp |
| POST | `/analyze` | Run pipeline for a query |
| POST | `/refresh` | Force reload all 20 countries into ChromaDB |

### POST `/analyze` — Request

```json
{
  "query": "What is the economic situation of India?"
}
```

### POST `/analyze` — Response

```json
{
  "query": "What is the economic situation of India?",
  "historical_background": "India has experienced...",
  "current_situation": "Recent news indicates...",
  "financial_summary": "GDP: $3.5 Trillion, Growth Rate: 6.8%...",
  "summary": "India's economy shows strong growth momentum..."
}
```

---

## Project Structure

```
geo_dummy_sequential_agent/
├── api.py                      # FastAPI entry point
├── config.py                   # All settings (API keys, model, chunk size, etc.)
├── state.py                    # LangGraph shared state (TypedDict)
├── pydantic_response.py        # Pydantic models (OrchestratorOutput, ETLReport)
├── data_loader.py              # Pre-load all 20 countries into ChromaDB
├── ssl_patch.py                # Global SSL bypass for corporate/restricted networks
├── requirements.txt
│
├── graph/
│   └── pipeline.py             # LangGraph StateGraph build + run
│
├── agents/
│   ├── controller_agent.py     # Routing + General + Unsupported handlers
│   ├── extractor_agent.py      # News + Wiki + Financial fetching (with cache)
│   ├── transform_agent.py      # Data cleaning + structuring
│   ├── correlation_agent.py    # Trend detection from news
│   └── orchestrator_agent.py  # Final LLM structured output
│
├── tools/
│   ├── extractor_tools.py      # read_news(), read_wiki()
│   ├── financial_tools.py      # fetch_financial_data(), World Bank + yfinance
│   ├── transform_tools.py      # extract_entities(), transform_news(), transform_wiki()
│   ├── correlation_tools.py    # build_correlation() — trend analysis
│   └── vector_tools.py         # ChromaDB indexing + RAG search node
│
└── services/
    ├── llm_service.py          # Ollama LLM (plain + structured output)
    ├── db_service.py           # ChromaDB persistent client + search
    ├── embedding_service.py    # Ollama embeddings (optional)
    └── cache_service.py        # Thread-safe in-memory cache (TTL-based)
```

---

## Supported Countries (Top 20)

USA, China, Germany, Japan, India, UK, France, Brazil, Canada, Russia,
South Korea, Australia, Italy, Spain, Mexico, Indonesia, Netherlands,
Saudi Arabia, Turkey, Switzerland

---

## Setup

### Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) running locally with `llama3.2` pulled

```bash
ollama pull llama3.2
```

### Install

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# or: source venv/bin/activate  (Linux/Mac)

pip install -r requirements.txt
```

### Configure

Set environment variables or edit `config.py`:

```python
NEWS_API_KEY    = "your_thenewsapi_key"   # thenewsapi.com (free tier available)
OLLAMA_MODEL    = "llama3.2"
OLLAMA_BASE_URL = "http://localhost:11434"
DB_PATH         = "./geo_db"
```

> Get a free API key at [thenewsapi.com](https://www.thenewsapi.com)

**On corporate/office networks** — if Ollama refuses connection, use `127.0.0.1` instead of `localhost`:

```bash
set OLLAMA_BASE_URL=http://127.0.0.1:11434   # Windows
python api.py
```

---

## Run

### Step 1 — Pre-load ChromaDB (first time only)

```bash
python data_loader.py
```

This loads all 20 countries (news + Wikipedia + financial) into ChromaDB. Takes ~2-3 minutes. Only needed once — DB stays fresh for 24 hours.

### Step 2 — Start API

```bash
python api.py
```

API starts at `http://localhost:8000`

- Swagger UI: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/`

---

## Example Requests

```bash
# Geopolitical query
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"query": "political situation in Germany"}'

# Financial query
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"query": "GDP and investment outlook for Japan"}'

# Force refresh all data
curl -X POST http://localhost:8000/refresh
```

---

## SSL Fix (Corporate Networks)

A dedicated `ssl_patch.py` handles SSL certificate issues on restricted networks. It patches:

| Library | Fix |
|---------|-----|
| `ssl` | `_create_unverified_context` |
| `urllib.request` | Custom unverified HTTPS handler |
| `requests.Session` | `verify=False` on all calls |
| `httpx` | `verify=False` (used by ChromaDB model download) |
| `curl_cffi` | `verify=False` (used by yfinance) |

This is automatically applied when `api.py` or `data_loader.py` is run.

---

## Key Dependencies

| Package | Purpose |
|---------|---------|
| `langgraph` | Sequential agent pipeline |
| `langchain-ollama` | Local LLM via Ollama |
| `chromadb` | Persistent vector store |
| `fastapi` + `uvicorn` | REST API server |
| `pydantic` | Structured LLM output + API models |
| `yfinance` | Stock index data |
| `requests` + `httpx` | HTTP calls |
