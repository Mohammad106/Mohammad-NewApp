# 📡 Signal Scout AI — MVP

> AI-powered marketplace connecting homeowners with local contractors via SMS dispatch and smart escrow.

---

## Project Structure

```
signal_scout_ai/
├── models.py          ← Pydantic data models: Job, Contractor, Contract
├── database.py        ← SQLite layer: schema, seed data, CRUD helpers
├── logic.py           ← AI parser · Contractor matching · Twilio SMS · Escrow
├── main.py            ← FastAPI REST backend (port 8000)
├── app.py             ← Streamlit frontend dashboard (port 8501)
├── seed_demo.py       ← One-shot demo data seeder
├── requirements.txt   ← Python dependencies
├── .env.example       ← Environment variable template
└── signal_scout.db    ← SQLite database (auto-created on first run)
```

---

## Quick Start in VS Code

### 1 — Prerequisites

- Python 3.11 or higher installed
- VS Code with the **Python** extension
- (Optional) Twilio account for real SMS
- (Optional) OpenAI or Anthropic API key for real LLM parsing

---

### 2 — Clone / Open the Project

```bash
# If using git
git clone <your-repo-url>
cd signal_scout_ai

# Or just open the folder in VS Code
code signal_scout_ai
```

---

### 3 — Create a Virtual Environment

Open the VS Code **Terminal** (`Ctrl+`` `) and run:

```bash
# Create venv
python -m venv .venv

# Activate (macOS / Linux)
source .venv/bin/activate

# Activate (Windows PowerShell)
.venv\Scripts\Activate.ps1
```

---

### 4 — Install Dependencies

```bash
pip install -r requirements.txt
```

---

### 5 — Configure Environment Variables

```bash
# Copy the template
cp .env.example .env
```

Open `.env` and set your values:

```
DEMO_MODE=true            # ← keep true to run offline without real API keys

# Add ONE of these if you want real AI parsing:
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Add these only if you want real SMS (leave blank for demo):
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
TWILIO_FROM_NUMBER=+1555xxxxxxx
```

> **`DEMO_MODE=true`** uses a heuristic AI parser and simulates SMS — no API keys required.

---

### 6 — Run the FastAPI Backend

In Terminal 1:

```bash
uvicorn main:app --reload --port 8000
```

You should see:
```
INFO │ Signal Scout AI — starting up
INFO │ Database initialised
INFO │ Uvicorn running on http://127.0.0.1:8000
```

**Interactive API docs:** http://localhost:8000/docs

---

### 7 — Run the Streamlit Frontend

Open a **second terminal** (`+` icon in VS Code terminal):

```bash
streamlit run app.py
```

The dashboard opens automatically at **http://localhost:8501**

---

### 8 — (Optional) Seed Demo Data

In a **third terminal**:

```bash
python seed_demo.py
```

This submits 3 sample jobs (plumbing, HVAC, electrical) and triggers the full
AI parse + contractor matching pipeline.

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Health check |
| `POST` | `/jobs` | Submit a job (triggers AI + SMS) |
| `GET` | `/jobs` | List all jobs |
| `GET` | `/jobs/{id}` | Get a single job |
| `GET` | `/jobs/{id}/accept?contractor_id=...` | Contractor accepts job |
| `GET` | `/contractors` | List all contractors |
| `GET` | `/contractors/match?job_id=...` | Score contractors for a job |
| `POST` | `/contracts` | Generate a contract |
| `GET` | `/contracts` | List all contracts |
| `POST` | `/contracts/{id}/fund` | Fund escrow |
| `POST` | `/contracts/{id}/complete` | Mark work complete |
| `POST` | `/contracts/{id}/release` | Release funds to contractor |

---

## Escrow Lifecycle

```
Pending ──fund()──► Funded ──complete()──► Completed ──release()──► Released
                                                      └──refund()──► Refunded
```

---

## Moving to Production

| Item | Upgrade Path |
|------|-------------|
| SQLite | PostgreSQL via `asyncpg` + Alembic migrations |
| Auth | JWT via `python-jose` or Auth0 |
| File uploads | S3 / Cloudflare R2 |
| SMS | Real Twilio credentials, set `DEMO_MODE=false` |
| LLM | Set real `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` |
| Deployment | Railway, Render, or AWS ECS |

---

## Tech Stack

- **Backend:** FastAPI + Uvicorn
- **Frontend:** Streamlit
- **Database:** SQLite (Pydantic v2 models)
- **AI Parsing:** OpenAI GPT-4o-mini or Anthropic Claude (with heuristic fallback)
- **SMS:** Twilio (simulated in demo mode)
