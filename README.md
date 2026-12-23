<div align="center">

# Machine Learning System for Early Detection of Equipment Failure

### Failure-risk prediction and decision support for startups and projects

Predict where a venture is likely to fail **before** time and money are spent: from market analysis and risk scoring to an ML risk model, SWOT, recommendations and AI agents.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-database-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Gemini](https://img.shields.io/badge/Google%20Gemini-LLM-8E75B2?logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-agents-1C3C3C)](https://www.langchain.com/langgraph)
[![Tests](https://img.shields.io/badge/tests-207%20passing-brightgreen)](#-testing)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Infosys Springboard Internship Project**

</div>

---

## 📌 Overview

Most startups and student projects don't fail because of one big mistake. They fail from risks nobody checked early: weak market demand, strong competitors, too little runway or poor planning.

This system takes a single project submission and returns a complete, explainable risk picture:

- 📊 **Market & competitor analysis**: target market, competitors and bottom-up TAM / SAM / SOM
- ⚠️ **Risk score** across five categories: financial, market, technical, operational, execution
- ✅ **Feasibility score** and a heuristic **success index**
- 🤖 **ML risk estimate** from a trained regression model, as an independent second opinion
- 🧭 **SWOT analysis**, **recommendations**, **risk mitigations** and an **execution roadmap**
- 💬 **AI agents** (Finance, Research, What-If) that answer questions about the project
- 📄 A downloadable **PDF assessment report**

Every score shows its **basis** (user input, AI estimate or source), so results stay transparent rather than black-box.

---

## 🖼️ Screenshots

| Project dashboard | Submit a project |
|:---:|:---:|
| ![Project dashboard](docs/screenshots/dashboard.png) | ![Submit project](docs/screenshots/submit-project.png) |
| **Market analysis** | **Risk assessment** |
| ![Market analysis](docs/screenshots/market-analysis.png) | ![Risk assessment](docs/screenshots/risk-assessment.png) |
| **SWOT matrix** | **Recommendations & mitigations** |
| ![SWOT matrix](docs/screenshots/swot-matrix.png) | ![Recommendations](docs/screenshots/recommendations.png) |

---

## ✨ Key Features

| Area | What it does |
|---|---|
| **Project intake** | Section-wise form for idea, market, resources and competitors. Unknown fields are marked explicitly instead of guessed. |
| **Market intelligence** | Gemini produces schema-validated JSON: market summary, target customers, competitors, growth direction and domain signals. Each section is validated separately, so one bad field never discards the whole analysis. |
| **Market sizing** | TAM, SAM and SOM computed by the backend from bottom-up inputs (customers × yearly price × reachable share), labelled as estimates. |
| **Risk & feasibility engine** | Deterministic, weighted scoring rubric with coverage thresholds. Missing inputs are excluded, never scored as zero. |
| **ML risk model** | Best of three scikit-learn regressors (Linear Regression, Random Forest, Gradient Boosting), trained on 7,000 generated projects. |
| **Strategy** | SWOT matrix, prioritised recommendations, risk mitigations and a step-by-step roadmap. |
| **AI agents** | LangGraph workflow with Finance (runway, break-even), Research (market evidence) and What-If (scenario re-scoring) agents. |
| **Reporting** | Streamlit dashboard with charts, plus a ReportLab PDF report of the full assessment. |
| **Reliability** | Retries on Gemini server errors and invalid JSON, timeouts, and graceful fallbacks: a SWOT failure never drops the calculated scores. |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U([User]) --> FE[Streamlit dashboard<br/>frontend/]
    FE -- REST / JSON --> API[FastAPI<br/>backend/routers]

    subgraph Services [backend/services]
        MA[Market & competitor<br/>analysis]
        RS[Risk & feasibility<br/>scoring]
        SW[SWOT generator]
        ML[ML risk model]
        RM[Recommendations<br/>& mitigations]
        AG[LangGraph agents<br/>Finance · Research · What-If]
        PDF[PDF report]
    end

    API --> Services
    MA & SW & RM & AG --> GEM[(Google Gemini API)]
    ML --> MOD[(ml/risk_model.joblib)]
    API --> DB[(PostgreSQL)]
```

### Workflow

```text
1. Submit      → project details in one form
2. Analyse     → Gemini market & competitor analysis, TAM/SAM/SOM
3. Score       → five risk categories, feasibility, success index + ML risk
4. SWOT        → strengths, weaknesses, opportunities, threats
5. Recommend   → recommendations, mitigations, roadmap
6. Explore     → agent Q&A, dashboard and PDF report
```

---

## 📐 How the Scoring Works

Scores are produced by a transparent, rule-based rubric ([full rubric](docs/SCORING_RUBRIC_V1.md)). Gemini only supplies labelled inputs; it never picks the numbers.

| Risk category | Weight | Based on |
|---|:---:|---|
| Financial | 25% | Runway compared with time to launch |
| Market | 25% | Market saturation and growth direction |
| Technical | 20% | Technical complexity |
| Operational | 15% | Regulatory exposure and operational complexity |
| Execution | 15% | Stage, founder commitment, team size, problem clarity |

- **Overall risk** = weighted average of scored categories (needs ≥ 3 categories and ≥ 70% weight coverage)
- **Success index** = 0.5 × feasibility + 0.5 × (100 − risk), a heuristic indicator rather than a calibrated probability
- The **ML model** gives an independent risk estimate from the same project inputs

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit, Altair |
| Backend API | FastAPI, Uvicorn, Pydantic |
| Database | PostgreSQL, SQLAlchemy |
| Generative AI | Google Gemini (`google-genai`) |
| Agents | LangGraph |
| Machine learning | scikit-learn, pandas, NumPy, joblib |
| Reports | ReportLab |
| Testing | pytest, httpx |

---

## 📁 Project Structure

```text
├── backend/                 FastAPI backend
│   ├── main.py              App entry point and startup
│   ├── database.py          Database connection and sessions
│   ├── models*.py           SQLAlchemy models
│   ├── schemas*.py          Request and response models
│   ├── routers/             API route handlers
│   └── services/            Market analysis, scoring, SWOT, ML, recommendations, agents, PDF report
├── frontend/                Streamlit dashboard and views
├── ml/                      ML risk model: dataset generator, training script, trained model
├── migrations/              Versioned PostgreSQL schema changes
├── docs/                    Scoring rubric and screenshots
├── tests/                   Pytest suite (207 tests)
├── requirements.txt
└── .env.example
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+ (tested on 3.12)
- PostgreSQL, with an empty database created
- A [Google Gemini API key](https://aistudio.google.com/apikey) (the free tier works)

### 1. Clone and install

```bash
git clone https://github.com/Sheersh09/Failure-Analyzer-AI.git
cd Failure-Analyzer-AI
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

### 2. Configure

```bash
copy .env.example .env          # Windows
# cp .env.example .env          # macOS / Linux
```

Set `DATABASE_URL` and `GEMINI_API_KEY` in `.env`. Tables are created automatically on first start.

### 3. Run

```bash
# Terminal 1: API (http://127.0.0.1:8000, docs at /docs)
python -m uvicorn backend.main:app --reload

# Terminal 2: dashboard (http://localhost:8501)
python -m streamlit run frontend/app.py
```

### 4. (Optional) Retrain the ML model

```bash
python -m ml.generate_dataset
python -m ml.train_model
```

---

## ⚙️ Configuration

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL connection string | *required* |
| `GEMINI_API_KEY` | Gemini API key | *required* |
| `GEMINI_MODEL` | Gemini model name | `gemini-3.5-flash-lite` |
| `GEMINI_TIMEOUT_MS` | Timeout for Gemini calls | `30000` |
| `GEMINI_ENABLE_SEARCH` | Google Search grounding (needs a paid key) | `false` |
| `GEMINI_RESEARCH_TIMEOUT_MS` | Timeout for the Search-grounded call | `60000` |
| `API_URL` | API address used by the dashboard | `http://127.0.0.1:8000` |
| `LOG_LEVEL` | API logging level | `INFO` |

---

## 🔌 API Reference

Interactive Swagger docs are available at **`/docs`** while the API is running.

| Method | Endpoint | Description |
|---|---|---|
| `POST` / `GET` | `/projects`, `/projects/{id}` | Create, list and fetch projects |
| `POST` / `GET` | `/projects/{id}/market-analysis` | Generate or fetch market & competitor analysis |
| `POST` / `GET` | `/v2/projects/{id}/assessment` | Risk, feasibility, success index and SWOT |
| `GET` | `/projects/{id}/ml-risk` | ML model risk estimate |
| `POST` / `GET` | `/milestone3/projects/{id}/recommendations-mitigations` | Recommendations and mitigations |
| `POST` | `/milestone3/projects/{id}/agent-question` | Ask the Finance, Research or What-If agent |
| `POST` / `GET` | `/projects/{id}/roadmap` | Execution roadmap |
| `GET` | `/projects/{id}/assessment-report` | Download the PDF report |
| `GET` | `/health`, `/health/db`, `/ready` | Health and readiness checks |

<details>
<summary><b>Example: ask the Finance agent</b></summary>

```http
POST /milestone3/projects/8/agent-question
Content-Type: application/json

{"agent": "finance", "question": "Does my runway cover launch?"}
```

```json
{
  "project_id": 8,
  "status": "complete",
  "result": {
    "answer": "...",
    "missing_inputs": ["runway_months"]
  }
}
```

</details>

---

## 🧪 Testing

```bash
python -m pytest -q
```

**207 tests** cover the scoring rubric, market-analysis parsing, SWOT validation, agents, API routes and error handling. Gemini calls are mocked and database tests use SQLite, so the suite runs offline.

---

## 👨‍💻 My Contributions

- **ML risk model** (`ml/`, `backend/services/ml_service.py`): synthetic dataset generator (7,000 projects, weighted risk formula), feature engineering, comparison of three regressors, and the model-serving service behind the `/ml-risk` endpoint.
- **AI integration layer** (`backend/services/`): schema-validated Gemini output, section-by-section validation, bottom-up market sizing, robust SWOT generation with retries, and error handling that keeps scores when the AI fails. This made risk and success scoring work on the free Gemini tier.

---

## 👥 Team

Built as a team project during the **Infosys Springboard Internship**:

Smrithi Krishna · Srinidhi Prabhakaran · Sharnithaa H · Sheersh Gupta · Sudarsan U

---

## ⚠️ Limitations & Future Scope

**Current limitations**
- Market figures and competitors are AI estimates from model knowledge; without Search grounding they are labelled unverified.
- Scoring weights are a heuristic rubric, not calibrated against real startup outcomes.
- No user authentication or project ownership checks yet.

**Future scope**
- Live web research for source-backed market data
- Calibrating scores on real startup outcome data
- User accounts and team workspaces

---

## 📄 License

Released under the [MIT License](LICENSE).

<div align="center">

⭐ If you found this project useful, consider giving it a star.

</div>
