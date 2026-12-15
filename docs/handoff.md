# Team handoff

## Open tasks from the AI-integration fix (feat/improve-analysis-assessment)

These are outside the AI-integration layer, so they are left for the owners.

| # | Area | Task | Notes |
|---|---|---|---|
| 1 | Backend router (`routers/assessments.py`) | Don't block assessment when the latest analysis attempt failed but an older complete V2 analysis exists. Use the latest `complete` one and tell the user it is older. | Today the latest attempt decides (`test_v2_failed_latest_market_does_not_use_older_success` asserts this). Failed attempts are now more common because an analysis whose output was invalid twice is saved as `failed` (502). |
| 2 | Backend | Retire the V1 assessment routes (`POST/GET /projects/{id}/assessment`, `create_assessment`, V1 `generate_swot`) once the frontend only uses V2. | V1 tests in `tests/test_assessment_workflow.py` go with them. |
| 3 | Frontend | Show sources and evidence labels: each finding's `evidence_status` (estimate / source_verified), competitor `verification_status`, and source links when `GEMINI_ENABLE_SEARCH=true` returns sources. Show `swot_analysis.status` (`partial` / `unavailable`) and its `limitation`. | Market size already shows the methodology caption and an "AI estimate" label. |
| 4 | ML | The ML rubric values differ from the V2 rubric (`docs/SCORING_RUBRIC_V1.md`), so the two risk scores can disagree. Align them or label which one the UI shows. The docstring says `ml.` but the folder is `ML/`. | No ML code was changed. |

## Environment

- `GEMINI_TIMEOUT_MS` default is now 30000 ms (was 12000). If your `.env` still sets 12000, raise it.
- `GEMINI_ENABLE_SEARCH=false` by default. Turning it on adds one Gemini call per analysis.

## LangGraph agent-question handoff

The user selects an agent and includes it with each request. The backend dispatches directly and keeps no selection state.

## Request

`POST /milestone3/projects/{project_id}/agent-question` accepts `agent` (`finance`, `research`, or `what_if`) and `question` (1 to 4000 characters after trimming). Unknown fields are rejected. Missing or invalid fields receive HTTP 422.

## Response

The response envelope contains `project_id`, `assessment_id`, `market_analysis_id`, `status`, `validation_status`, `result`, `errors`, and `limitations`; it does not include agent selection. Finance result fields: `answer`, `calculation_results`, `calculation_table`, `missing_inputs`, `limitations`. Research result fields: `answer`, `claims`, `sources_used`, `missing_information`, `limitations`, `status`. What-If result fields: `answer`, `applied_modifications`, `modification_report`, `before_scores`, `after_scores`, `score_unavailable_reasons`, `changed_metrics`, `missing_inputs`, `explanations`, `limitations`, `status`.

`modification_report` is a list of `{modification, status, detail}` objects; `status` is `applied` or `unsupported`. `score_unavailable_reasons` has exactly `risk`, `feasibility`, and `success` keys, each containing a list of strings. Lists are empty when the corresponding score is available at both baseline and scenario. Scores may be `null` when the existing V2 coverage checks cannot produce them.
