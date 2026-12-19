# ResearchIQ — Intelligent Semantic Paper Retrieval System

AI-powered research paper search with semantic retrieval, cross-encoder reranking, explainable results, plagiarism detection, and Claude-powered analysis.

## Architecture

```
User Query
    ↓
NLP Preprocessing (NLTK + spaCy)
    ↓
BGE Embedding (BAAI/bge-small-en-v1.5)
    ↓
FAISS IVFFlat Retrieval (Top-50 candidates)
    ↓
MySQL Paper Fetch
    ↓
Cross-Encoder Reranking (ms-marco-MiniLM-L-6-v2)
    ↓
Match % Calibration + Threshold Filtering
    ↓
Explainability Layer
    ↓
Ranked Results
```

## Tech Stack

- **Backend**: Flask 3.0
- **Database**: MySQL (PyMySQL)
- **Embeddings**: `BAAI/bge-small-en-v1.5` via Sentence Transformers
- **Vector Index**: FAISS IVFFlat (inner product / cosine)
- **Reranker**: `cross-encoder/ms-marco-MiniLM-L-6-v2`
- **AI Analysis**: Claude API (claude-sonnet-4-20250514)
- **NLP**: NLTK + spaCy
- **Frontend**: Tailwind-inspired custom CSS, vanilla JS

## Prerequisites

- Python 3.10+
- MySQL 8.0+
- 4GB+ RAM (for model loading)
- `papers` table with 10,000+ papers already in MySQL

## Required MySQL Table Schema

Your `papers` table must have at minimum:

```sql
CREATE TABLE papers (
    paper_id     INT PRIMARY KEY AUTO_INCREMENT,
    title        VARCHAR(500),
    authors      TEXT,
    abstract     TEXT,
    keywords     TEXT,
    year         INT,
    venue        VARCHAR(200),
    source_url   VARCHAR(500),
    citations    INT DEFAULT 0
);
```

## Installation

### 1. Clone and setup environment

```bash
git clone <repo>
cd researchiq
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows
pip install -r requirements.txt
```

### 2. Download spaCy model

```bash
python -m spacy download en_core_web_sm
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

```env
FLASK_SECRET_KEY=your-very-secret-key-change-this
DB_HOST=localhost
DB_PORT=3306
DB_NAME=researchiq_db
DB_USER=root
DB_PASSWORD=your_mysql_password
ANTHROPIC_API_KEY=sk-ant-...
FLASK_ENV=development
```

### 4. Initialize database schema

The app auto-creates required tables (`users`, `user_searches`, `saved_papers`, etc.) on first run. It does **not** touch `papers`.

### 5. Create admin user

```bash
flask create-admin
```

### 6. Build FAISS Index

This embeds all papers and builds the vector index. Run once, or rebuild when papers are added:

```bash
flask build-index
```

This will:
- Load `BAAI/bge-small-en-v1.5` (~130MB download on first run)
- Embed all papers in batches of 500
- Build IVFFlat index
- Save `faiss_index.bin` and `faiss_index_meta.pkl`

**For 10,000 papers**: ~5-10 minutes, ~1.5GB RAM peak.

### 7. Run the application

```bash
flask run
# or
python app.py
```

Visit: `http://localhost:5000`

## Production Deployment

```bash
gunicorn -w 2 -b 0.0.0.0:5000 --timeout 120 app:app
```

> Use 2 workers max — models are loaded per-worker and consume RAM.

## Features

| Module | Description |
|--------|-------------|
| Semantic Search | BGE embedding + FAISS + cross-encoder reranking |
| Match % | Calibrated sigmoid from cross-encoder logits |
| Explainability | Concept overlap, strength breakdown per paper |
| AI Summary | Claude API: findings, methodology, novelty score |
| Research DNA | AI: research type, techniques, metrics, impact |
| Multi-Paper Compare | Side-by-side + AI comparative analysis |
| Plagiarism Checker | Semantic similarity against full index |
| Personalized Recs | Based on search history embedding |
| Bookmarks | Collections with notes |
| Admin Panel | Index rebuild, user management, analytics |

## Match Percentage Calibration

Cross-encoder scores are converted to percentages using a calibrated sigmoid:

- `> 5.0` raw score → ~90-99% match
- `2.0–5.0` → ~70-90%
- `0.0–2.0` → ~50-70%
- `< 0.0` → filtered out (below threshold)

Default threshold: **40%** (configurable via `MATCH_THRESHOLD` in `.env`)

## Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_HOST` | localhost | MySQL host |
| `DB_NAME` | researchiq_db | Database name |
| `ANTHROPIC_API_KEY` | — | Claude API key |
| `EMBEDDING_MODEL` | BAAI/bge-small-en-v1.5 | Bi-encoder model |
| `RERANKER_MODEL` | cross-encoder/ms-marco-MiniLM-L-6-v2 | Cross-encoder |
| `TOP_K_RETRIEVAL` | 50 | FAISS candidates |
| `TOP_N_RERANK` | 10 | Final results |
| `MATCH_THRESHOLD` | 40 | Min match % to show |
| `FAISS_INDEX_PATH` | faiss_index.bin | Index file path |

## Folder Structure

```
researchiq/
├── app.py                    # Flask app factory
├── requirements.txt
├── .env.example
├── modules/
│   ├── nlp_processor.py      # Preprocessing, intent
│   ├── vector_retrieval.py   # FAISS index + BGE embeddings
│   ├── reranker.py           # Cross-encoder + match %
│   ├── search_engine.py      # Full pipeline orchestrator
│   ├── plagiarism.py         # Plagiarism detection
│   ├── ai_summary.py         # Claude API integration
│   └── database.py           # MySQL helpers + schema
├── routes/
│   ├── auth.py               # Login, register, logout
│   ├── search.py             # Dashboard, search, recs
│   ├── papers.py             # Detail, save, bookmarks
│   ├── plagiarism.py         # Plagiarism checker
│   ├── admin.py              # Admin panel
│   └── api.py                # AJAX JSON endpoints
└── templates/
    ├── base.html             # Sidebar layout
    ├── auth/login.html
    ├── auth/register.html
    ├── search/dashboard.html
    ├── search/search.html
    ├── search/recommendations.html
    ├── search/compare.html
    ├── papers/detail.html
    ├── papers/bookmarks.html
    ├── plagiarism/checker.html
    ├── admin/dashboard.html
    └── admin/users.html
```
