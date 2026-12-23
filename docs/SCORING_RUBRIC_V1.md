# Scoring Rubric v1.0

This documents the current deterministic implementation in `backend/services/feasibility.py`. Scores are heuristics, not validated predictions. Higher risk scores mean more risk; higher feasibility scores mean more feasibility. Round factor averages and aggregates with `int(value + 0.5)`. Missing or unsupported inputs are excluded, never scored as zero.

## Risk

### Category factors

Each category is the arithmetic mean of its available factors. A category is `insufficient_information` when no factor is available, `partially_assessed` when some factors or required inputs are missing, and otherwise `assessed`.

| Category | Implemented factors and mappings |
|---|---|
| Financial | Runway / target-launch-month ratio: `>= 2.0` → 25; `>= 1.0` → 45; `>= 0.5` → 70; `< 0.5` → 90. Both values must be positive integers. Budget is not treated as secured funds. Secured funding, burn rate, and operating costs are uncollected, so this remains a proxy/partial assessment. Basis is `user_provided` when the ratio is scored, otherwise `unknown`. |
| Market | Saturation: low 20, moderate 45, high 70, oversaturated 90; trend: declining 75, stagnant 60, moderate growth 40, high growth 25. Both source-verified inputs with registered references and labeled AI estimates can score; yearly numeric observations remain source-only. If the user reports no competitors and a verified, sourced competitor exists, add a 75 conflict factor. Available factors are averaged. Basis is `sourced` only when every contributing factor is source-verified; otherwise it is `estimated`. |
| Technical | Milestone 1 technical complexity with `source_verified`, `user_provided`, or `estimate` status maps low 20, medium 50, high 80. Unknown/unsupported evidence is excluded. |
| Operational | Mean of supported regulatory exposure and operational complexity signals, each mapped low 20, medium 50, high 80. Estimated inputs score and the category reports `basis="estimated"`; all source-verified inputs report `sourced`. |
| Execution | Mean of available factors: stage Idea 80, Prototype 65, MVP 45, Live 30, Revenue 20; commitment Full-time 25, Part-time 55, Student 65; team size 1 → 75, 2 → 55, 3–4 → 40, 5+ → 30; inverse problem clarity low → 80, medium → 50, high → 20. Skills and relevant experience are not inferred. Basis is `estimated` when the problem-clarity estimate is scored, `sourced` when only a source-verified clarity signal is scored, otherwise `user_provided`. |

Risk aggregate weights: Financial 25%, Market 25%, Technical 20%, Operational 15%, Execution 15%. Include only scored categories and renormalize their weights. Return a null aggregate unless at least three categories are scored and represented weight is at least 70%. `scoring_coverage_pct` is the sum of scored category weights. `key_risk_factors` lists category factors from the highest-scoring (riskiest) category down.

Risk bands: 0–34 Low, 35–59 Moderate, 60–79 High, 80–100 Critical. A null score has level `unknown`.

## Feasibility

Each metric is the arithmetic mean of its available factors. Missing factors do not become zero. Incomplete proxies or information produce `partially_assessed`; no usable factors produce a null score and `insufficient_information`.

| Metric | Implemented factors and mappings |
|---|---|
| Financial Sustainability | Invert the runway/launch risk factor (`100 - risk factor`). Budget alone contributes no score. Funding, burn rate, and operating costs are uncollected, so this is partial. |
| Team Capability | Mean of available proxies: team size `min(size × 25, 100)`; role coverage `round(100 × distinct recognized roles / 4)` for Engineering, Domain, Sales/Marketing, Operations; commitment Full-time 90, Part-time 60, Student 45. Skills and experience are not assessed. |
| Competitive Advantage | Source-verified differentiation with registered source IDs or a labeled estimate: weak 25, moderate 55, strong 80. Unknown/unsupported differentiation is null. |
| Resource Availability | Mean of available runway/launch inverse-risk factor and role-coverage percentage. Budget is not available cash; requirements and secured funding are not collected, so this is partial. |

Feasibility aggregate weights: Financial Sustainability 30%, Team Capability 25%, Competitive Advantage 25%, Resource Availability 20%. Include only scored metrics and renormalize their weights. Return a null aggregate unless at least three metrics are scored and represented weight is at least 75%. Therefore, the three other metrics can qualify with 80% coverage when each is assessable. `scoring_coverage_pct` is the sum of scored metric weights.

Feasibility bands: 75–100 `high_feasibility`, 55–74 `feasible_with_minor_adjustments`, 35–54 `moderate_feasibility`, 0–34 `low_feasibility`. A null score has level `unknown`.

## Success index

Calculate only when both risk and feasibility aggregates meet their coverage gates:

`round(0.50 × feasibility_score + 0.50 × (100 - overall_risk_score))`, clamped to 5–95.

Labels: 5–39 Low, 40–69 Moderate, 70–95 High. Otherwise return null with label `unknown` and `insufficient_information` coverage. When either aggregate is partial, the prediction coverage is partial. The output interpretation is `heuristic_not_calibrated_probability` and `calibrated` is false; no historical outcome calibration exists.

## Evidence and missing inputs

- Market risk/feasibility uses only compatible `schema_version="2.0"` context. Source-based signals require the source references checked by the V2 models.
- `estimate` means an unverified AI judgment and does not require references. `source_verified` requires registered source IDs; any supplied unknown source ID is rejected. User-provided competitor names stay separate from AI-suggested competitors.
- The Project model currently lacks `current_stage`, `team_size`, `team_roles_covered`, `founder_commitment`, and `target_launch_months`. Safe attribute reads leave these unavailable until the backend adds them. Runway or target launch missing/nonpositive means no runway proxy.
- MarketAnalysis quality limitations, missing information, and assumptions are propagated by assessment orchestration. They do not become numerical penalties by themselves. The free-tier live path has no Search grounding; market/domain estimates are explicitly labeled and are not external research.
- The runway/launch ratio is only a timing proxy; it does not estimate cash needs, burn, costs, or funding. Team measures are capacity proxies, not skill assessments. Competitor and market classifications may use clearly labeled estimates. None of these heuristic mappings is statistically calibrated.
- Model labels come from Gemini calls at temperature 0, so re-running the same project gives near-identical inputs. Market size (TAM/SAM/SOM) is a bottom-up estimate for display only and never feeds scoring.
