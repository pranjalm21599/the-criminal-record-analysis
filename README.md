# Criminal Network Analysis System

An AI-powered investigation platform that unifies FIR documents, call detail records (CDRs), and financial transactions into a single knowledge graph — then applies network analysis, anomaly detection, and Gemini-powered Q&A to surface hidden links, rank suspects by risk, and answer investigators' questions with evidence.

## 🎯 The Problem

Police and financial intelligence data are often siloed across FIR reports, telecom CDR exports, and bank transaction logs. Manually cross-referencing phone numbers, accounts, and suspects across cases takes weeks and misses indirect connections.

## 💡 What This System Does

It consolidates all case evidence into **one Neo4j knowledge graph** paired with **SQLite structured storage**:

- **Who connects two cases?** → shortest path between entities
- **Who is central to the network?** → degree, betweenness, closeness, and eigenvector/PageRank centrality
- **Which people form a group?** → Louvain community detection
- **Which transfers or call patterns look suspicious?** → rule-based + IsolationForest anomaly detection
- **How are suspects connected?** → plain-English Q&A backed by graph and analysis evidence

**Person projection:** two people are linked if they share an intermediate entity — such as a phone number, bank account, or FIR — even when they never directly communicated.

## 🏗️ Architecture (Lightweight 3-Container Stack)

Designed to run smoothly on low-spec hardware (~880 MiB total RAM) using **3 memory-capped Docker containers**:

```
                     INVESTIGATOR'S BROWSER
               React Dashboard (Vite) — :5173
    [Overview] [Network Graph] [Cases] [Upload] [AI Chat]
                             │
                   Vite Proxy (/api, /graph, /analysis, /chat)
                             ▼
               Unified FastAPI Server (`cnas_api`) — :8000
      ┌──────────┬──────────┬──────────┬──────────┬──────────┐
      │ Ingestion│   NLP    │  Graph   │ Analysis │ AI Chat  │
      │ /cases   │ /extract │ /graph   │/analysis │ /chat    │
      │ /upload  │          │ /analytics          │          │
      │ /records │          │          │          │          │
      └────┬─────┴──────────┴────┬─────┴──────────┴──────────┘
           │                     │
           ▼                     ▼
      SQLite (`cnas.db`)    Neo4j 5.15 (`cnas_neo4j`)
      Structured records    Knowledge graph (:7474 / :7687)
```

| Container | Service | Port(s) | Memory Limit | Stack |
|-----------|---------|---------|--------------|-------|
| `cnas_frontend` | Dashboard UI & Dev Proxy | `5173` | `384m` | React 18 · Vite 5 · Cytoscape.js |
| `cnas_api` | Unified Backend, NLP, Graph, Analysis & AI | `8000` | `512m` | FastAPI · SQLAlchemy (SQLite) · NetworkX · scikit-learn · Gemini |
| `cnas_neo4j` | Knowledge Graph DB | `7474`, `7687` | `512m` | Neo4j 5.15 Community (heap 128–256m, pagecache 128m, APOC) |

Every endpoint is served from `http://localhost:8000` with interactive Swagger docs at `http://localhost:8000/docs`.

## 🚀 Quick Start

### Prerequisites

- **Docker Desktop 20.10+**
- Python 3.11+ (optional, for running helper scripts in `integration/`)
- Node.js 20+ (only if running the frontend outside Docker)

### 1. Clone the Repository

```bash
git clone https://github.com/pranjalm21599/the-criminal-record-analysis.git
cd the-criminal-record-analysis
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Optional — set a **Gemini API key** in `.env` (free at https://aistudio.google.com/) if you want AI Chat enabled:

```env
GEMINI_API_KEY=your-key-here
```

> All ingestion, graph visualization, case management, and network analysis features work fully even without `GEMINI_API_KEY`.

### 3. Build and Start

```bash
docker compose up --build -d
```

### 4. Verify Services

```bash
python integration/health_check.py
```

Expected output:

```
[OK]   Unified API          running at http://localhost:8000/health [healthy]
[OK]   Frontend             running at http://localhost:5173
```

### 5. Open the Dashboard

- **Dashboard:** http://localhost:5173
- **Cases & Case Files:** http://localhost:5173/cases
- **Network Graph:** http://localhost:5173/graph
- **Upload Evidence:** http://localhost:5173/upload
- **AI Chat:** http://localhost:5173/chat
- **Unified API Docs:** http://localhost:8000/docs
- **Neo4j Browser:** http://localhost:7474 (`neo4j` / `cnas_password`)

## 📋 Common Commands

| Command | Description |
|---------|-------------|
| `docker compose up -d` | Start the 3 containers |
| `docker compose up --build -d` | Rebuild and start |
| `docker compose down` | Stop containers (keeps `neo4j_data`, `sqlite_data`, `uploads_data` volumes) |
| `docker compose down -v` | Stop and delete all data volumes (full reset) |
| `docker compose logs -f api` | Tail unified API logs |
| `python integration/health_check.py` | Verify API and Frontend health |
| `python integration/data_pipeline.py` | Load demo scenario via API |

## 🖥️ Using the Dashboard

| Page | Features |
|------|----------|
| **Overview /** | Case/entity stat cards, top risk scores table, detected communities, transaction & call anomaly summaries |
| **Network Graph /graph** | Interactive Cytoscape graph (`CoSE-Bilkent`, `Dagre`, `Circle`, `Grid`), entity search, zoom controls, **Fullscreen** view toggle, and node inspection |
| **Cases /cases** | Create/search cases, click any case to inspect uploaded **FIR Files**, **Call Records**, **Transactions**, **Extracted Entities**, and jump directly to **View Network Graph** |
| **Upload /upload** | Inline **+ Quick Case** creation, click or drag-and-drop upload for FIRs (`.pdf`/`.txt`), CDR CSVs, and Transaction CSVs |
| **AI Chat /chat** | Evidence-grounded Q&A powered by Gemini |
| **Map /map** | Placeholder page (geocoding not yet implemented) |

## 🛠️ Running Without Docker

Start Neo4j (e.g. `docker compose up -d neo4j` or a local Neo4j instance), then run the unified API and frontend directly:

```bash
# 1. Unified API (from repo root)
pip install -r requirements.api.txt
set PYTHONPATH=backend;.
uvicorn app.main:app --app-dir backend --reload --port 8000

# 2. Frontend
cd frontend
npm install
npm run dev
```

On Windows PowerShell:

```powershell
$env:PYTHONPATH = "backend;."
uvicorn app.main:app --app-dir backend --reload --port 8000
```

## 📡 Unified API Reference (`http://localhost:8000`)

### Core, Cases & Upload
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Checks SQLite database and Neo4j connectivity |
| `POST` | `/cases/` | Create a case |
| `GET` | `/cases/` | List cases with FIR/call/transaction/entity counts |
| `GET` | `/cases/{id}` | Get case details |
| `GET` | `/cases/{id}/summary` | Get case summary |
| `DELETE` | `/cases/{id}` | Delete a case |
| `POST` | `/upload/fir` | Upload PDF/TXT FIR → extract → clean → build graph |
| `POST` | `/upload/call-records` | Upload CDR CSV → save records & add `CALLED` / `USES_PHONE` edges |
| `POST` | `/upload/transactions` | Upload Transaction CSV → save records & add `TRANSFERRED_TO` / `OWNS_ACCOUNT` edges |
| `GET` | `/records/firs` | List FIRs (with filename, raw text, and extracted entities) |
| `GET` | `/records/calls` | List call records |
| `GET` | `/records/transactions` | List transactions |
| `GET` | `/records/entities` | Search or list extracted entities (`q` optional when `case_id` is passed) |

### NLP, Graph, Analysis & AI Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/extract/text` | Extract entities, FIR header, and crime categories |
| `POST` | `/extract/fir/{fir_id}` | Structured FIR extraction |
| `POST` | `/extract/phones` | Extract phone numbers |
| `POST` | `/extract/cdr` | Analyze CDR text |
| `POST` | `/extract/batch` | Batch extraction |
| `GET` | `/graph/stats` | Node and relationship counts |
| `GET` | `/graph/search?q=` | Search entities in Neo4j |
| `GET` | `/graph/person/{name}/network?depth=2` | Ego network for a person |
| `GET` | `/graph/shortest-path?person1=&person2=` | Shortest path between two people |
| `GET` | `/graph/full` | Full graph for visualization |
| `POST` | `/graph/build/from-extraction` | Build graph nodes/edges from extracted entities |
| `POST` | `/graph/transaction` | Add transaction edge to graph |
| `POST` | `/graph/call` | Add call edge to graph |
| `GET` | `/analysis/centrality` | Degree, betweenness, closeness, eigenvector/PageRank |
| `GET` | `/analysis/communities` | Louvain community detection |
| `GET` | `/analysis/anomalies/transactions` | Flagged transaction anomalies (rules + IsolationForest) |
| `GET` | `/analysis/anomalies/calls` | Flagged call pattern anomalies |
| `GET` | `/analysis/risk/all` | Explainable 0–100 risk scores for all persons |
| `GET` | `/analysis/risk/{person_name}` | Risk score for a specific person |
| `POST` | `/analysis/run-full-analysis` | Run full analysis pipeline |
| `POST` | `/chat/` | Multi-turn AI chat |
| `POST` | `/chat/ask` | Single evidence-backed question |
| `POST` | `/chat/reset` | Reset chat history |
| `GET` | `/chat/sample-questions` | Sample investigator questions |

## 📁 Sample Data

- `sample_data/` — Linked Mumbai/Delhi scenario (`sample_fir.txt`, `sample_fir_delhi.txt`, `sample_call_records.csv`, `sample_transactions.csv`)
- `sample_data/synthetic/` — 10 synthetic training/test cases (`synthetic_fir_001.txt` – `synthetic_fir_010.txt`, `synthetic_call_records.csv`, `synthetic_transactions.csv`)

## 📂 Repository Layout

```
.
├── backend/
│   └── app/
│       ├── db/                  # SQLite/SQLAlchemy engine & session setup
│       ├── models/              # Case, FIR, Entity, CallRecord, Transaction models
│       ├── routers/             # cases, upload, records, health, unified_services
│       ├── schemas/             # Pydantic schemas
│       ├── services/            # entity_cleaner & internal service clients
│       ├── config.py            # Environment settings
│       └── main.py              # Unified FastAPI application
├── nlp_service/app/extractors.py    # Regex + structured FIR + optional spaCy NER
├── graph_service/app/graph_builder.py # Neo4j graph construction & queries
├── analysis_service/app/analyzer.py # NetworkX centrality, Louvain, IsolationForest, risk
├── ai_service/app/chat_engine.py    # Intent routing + Gemini Q&A
├── frontend/
│   ├── src/
│   │   ├── pages/               # Overview, NetworkGraph (with Fullscreen), Cases, Upload, Chat, MapPage
│   │   ├── context/AppContext.jsx
│   │   └── services/api.js
│   └── vite.config.js           # Polling watcher + SPA-safe API proxy
├── integration/                 # health_check.py & data_pipeline.py
├── sample_data/                 # Linked demo scenario & synthetic/ 10-case dataset
├── Dockerfile.api               # Unified Python API image
├── requirements.api.txt         # Slim unified Python dependencies
├── docker-compose.yml           # 3-container lightweight stack (neo4j, api, frontend)
├── .env.example
├── Makefile
└── README.md
```

## 📄 License

MIT License — feel free to use, modify, and distribute.
