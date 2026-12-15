# Team handoff

Status after the AI-integration fix (branch `feat/improve-analysis-assessment`). Scoring rules are in [`SCORING_RUBRIC_V1.md`](SCORING_RUBRIC_V1.md).

## What is done

- **Market analysis (`services/gemini_service.py`)**: one Gemini call (temperature 0) with a JSON schema. Each section is checked on its own, so one bad field no longer empties the whole analysis. TAM/SAM/SOM are computed bottom-up by the backend (customers × yearly price × shares) and labelled low-confidence estimates; they are not scored. Invalid output is retried once; if still invalid the attempt is saved as `failed` (HTTP 502).
- **Scoring works without Search**: labelled AI estimates feed Market, Technical, Operational and Execution, so risk, feasibility and the success index are calculated (live test: risk 37 at 100% coverage, feasibility 63, success 63).
- **SWOT V2 (`services/swot.py`)**: JSON schema, invalid points dropped, max 5 per quadrant, one retry when a quadrant has fewer than 3 points. A SWOT failure (quota, timeout, invalid output) no longer discards the scores; SWOT is returned as `unavailable` or `partial` with a reason.
- **Backend, database and frontend items from earlier handoffs** (five new Project fields, V2 analysis/assessment POST/GET, V2 storage, agent selector and per-agent rendering) are in place.

## Environment

| Variable | Default | Notes |
|---|---|---|
| `GEMINI_TIMEOUT_MS` | 30000 | Was 12000. Raise it in your own `.env` if it still says 12000. |
| `GEMINI_ENABLE_SEARCH` | false | Google Search grounding is not available on the free Gemini tier. With a paid key, `true` adds one call per analysis and source-backed evidence. |

Run tests with `.venv\Scripts\python -m pytest -q`. Today's merge from `main` added `reportlab`, so run `pip install -r requirements.txt` once.

## Work left

### Backend
1. **Assessment prerequisite (`routers/assessments.py`)**: today the latest analysis attempt decides. If it failed, assessment is blocked even when an older complete V2 analysis exists. Use the latest complete one and tell the user it is older. Update `test_v2_failed_latest_market_does_not_use_older_success` to match.
2. **Retire V1 assessment**: once the frontend uses only V2, remove `POST/GET /projects/{id}/assessment`, `create_assessment` and V1 `generate_swot`, plus `tests/test_assessment_workflow.py`.
3. **Optional, needs frontend too**: add a few project questions that replace AI guesses with user facts, such as "Does the product handle regulated data (health, finance)?" and "Do you have pilots or paying customers?". They would feed the Operational and Market risk inputs as `user_provided`.

### Frontend
1. **Evidence labels**: show each finding's `evidence_status` (estimate / source_verified), competitor `verification_status` (AI suggestions are `unverified`) and source links when sources exist.
2. **SWOT status**: when `swot_analysis.status` is `partial` or `unavailable`, show its `limitation` text instead of empty boxes.
3. **Null overall scores (`frontend/views/risk.py`)**: the view reads `risk.basis` and `risk.score_unavailable_reasons`, which the V2 API does not return. Use `scoring_coverage_pct` and each category's `missing_information` to explain a null score.
4. **Stale text (`frontend/views/strategy.py` line ~127)**: remove the "agent could not determine…" warning; the user now picks the agent.
5. **Success index wording**: label it "success index (heuristic)", not a probability.

### ML (owner of `ML/`)
- The ML rubric values differ from `SCORING_RUBRIC_V1.md`, so the ML risk score and the V2 risk score can disagree. Align them or label which one the UI shows. A docstring says `ml.` while the folder is `ML/`.

## Agent-question API (Milestone 3)

The user selects an agent and includes it with each request. The backend dispatches directly and keeps no selection state.

### Request

`POST /milestone3/projects/{project_id}/agent-question` accepts `agent` (`finance`, `research`, or `what_if`) and `question` (1 to 4000 characters after trimming). Unknown fields are rejected. Missing or invalid fields receive HTTP 422.

### Response

The response envelope contains `project_id`, `assessment_id`, `market_analysis_id`, `status`, `validation_status`, `result`, `errors`, and `limitations`; it does not include agent selection. Finance result fields: `answer`, `calculation_results`, `calculation_table`, `missing_inputs`, `limitations`. Research result fields: `answer`, `claims`, `sources_used`, `missing_information`, `limitations`, `status`. What-If result fields: `answer`, `applied_modifications`, `modification_report`, `before_scores`, `after_scores`, `score_unavailable_reasons`, `changed_metrics`, `missing_inputs`, `explanations`, `limitations`, `status`.

`modification_report` is a list of `{modification, status, detail}` objects; `status` is `applied` or `unsupported`. `score_unavailable_reasons` has exactly `risk`, `feasibility`, and `success` keys, each containing a list of strings. Lists are empty when the corresponding score is available at both baseline and scenario. Scores may be `null` when the existing V2 coverage checks cannot produce them.

Frontend contract: send `agent` (`finance`, `research`, `what_if`) and `question` on every request; keep the selection between questions. Errors: 422 invalid request, 404 project not found, 409 Assessment V2 or market context missing, 502 agent failure, 504 timeout, 500 context or database error.
