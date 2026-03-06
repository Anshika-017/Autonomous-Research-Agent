# 🦞 OpenClaw — Autonomous Founder Research Agent

Full-stack AI research system using every tool in the stack:
**FastAPI · LangGraph · GPT-4o · Playwright · Tavily · ChromaDB · Neo4j · BeautifulSoup · RAG**

---

## Architecture

```
Frontend (React + Vite)
    │  WebSocket stream + REST
    ▼
FastAPI Backend
    │
LangGraph Agent (state machine)
    ├── Node: Tavily Search
    ├── Node: Playwright Browser + BS4 Scrape
    ├── Node: RAG (ChromaDB embed + retrieve)
    ├── Node: Neo4j Knowledge Graph update
    └── Node: GPT-4o Synthesis
```

---

## Prerequisites

- Python 3.11+
- Node.js 18+
- Docker (for Neo4j)
- Playwright browsers

---

## Quick Start

### 1. Clone & install

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

# Frontend
cd ../frontend
npm install
```

### 2. Start Neo4j (Docker)

```bash
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/openclaw123 \
  neo4j:5
```

### 3. Configure environment

```bash
cp backend/.env.example backend/.env
# Edit backend/.env with your API keys
```

### 4. Run

```bash
# Terminal 1 — Backend
cd backend && uvicorn api.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend && npm run dev
```

Open http://localhost:5173

---

## API Keys Needed

| Key | Where to get |
|-----|-------------|
| `OPENAI_API_KEY` | platform.openai.com |
| `TAVILY_API_KEY` | tavily.com (free tier available) |

Neo4j runs locally via Docker — no external key needed.

---

## Features

- 🔍 **Tavily Search** — deep web search with AI-optimized results
- 🌐 **Playwright** — real browser automation, JS-rendered pages
- 🍜 **BeautifulSoup** — structured HTML scraping & extraction
- 🧠 **ChromaDB + RAG** — embed all scraped content, retrieve relevant chunks
- 🕸 **Neo4j** — knowledge graph of entities, relationships, companies
- 🤖 **GPT-4o via LangGraph** — multi-step reasoning agent
- 📡 **WebSocket streaming** — live agent steps in the UI
- 📊 **React dashboard** — radar chart, timeline, source cards, export
