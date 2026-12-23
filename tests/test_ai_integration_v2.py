from types import SimpleNamespace

import pytest
from google.genai.errors import APIError
from backend.models import Project
from backend.services import assessment_service, feasibility, gemini_service
from backend.services.ai_models import MarketAnalysisV2


def test_grounding_metadata_becomes_source_records_and_queries():
    response = SimpleNamespace(
        text="Energy storage market grew",
        candidates=[
            SimpleNamespace(
                grounding_metadata=SimpleNamespace(
                    web_search_queries=["energy storage market"],
                    grounding_chunks=[
                        SimpleNamespace(
                            web=SimpleNamespace(
                                title="Market report",
                                uri="https://example.org/report",
                                domain="Example",
                            )
                        )
                    ],
                    grounding_supports=[
                        SimpleNamespace(
                            grounding_chunk_indices=[0],
                            segment=SimpleNamespace(
                                text="Annual market growth was reported."
                            ),
                        )
                    ],
                )
            )
        ],
    )

    sources, queries = gemini_service.extract_grounding_sources(response)

    assert sources[0]["url"] == "https://example.org/report"
    assert sources[0]["supporting_excerpt"] == (
        "Annual market growth was reported."
    )
    assert sources[0]["publisher"] == "Example"
    assert queries == ["energy storage market"]


def test_v2_research_timeout_is_reported_as_timeout(monkeypatch):
    class Models:
        def generate_content(self, **kwargs):
            raise TimeoutError("research timed out")

    monkeypatch.setattr(
        gemini_service,
        "get_client",
        lambda: SimpleNamespace(models=Models()),
    )

    with pytest.raises(
        TimeoutError,
        match="Gemini analysis timed out",
    ):
        gemini_service.generate_market_analysis_v2(
            SimpleNamespace(industry="Energy"),
            8,
        )


def test_market_v2_rejects_unknown_source_references():
    payload = {
        "schema_version": "2.0", "project_id": 1, "generated_at": "2026-12-01T00:00:00Z",
        "model": "test", "research_status": "partial",
    }
    payload["market_analysis"] = {
        "summary": "", "target_market_description": "",
        "market_size": {"tam": None, "sam": None, "som": None, "cagr_pct": None},
        "growth_trends": {"trend_direction": "unknown", "yearly_series": [], "summary": ""},
        "opportunities": [], "challenges": [], "data_date_range": {"start_year": None, "end_year": None},
    }
    payload["competitor_analysis"] = {
        "status": "unavailable", "status_reason": "No research", "saturation_level": "unknown",
        "competitors": [], "comparisons": [], "differentiation_assessment": {
            "level": "unknown", "rationale": "", "source_ids": ["missing"], "evidence_status": "insufficient_information"
        },
    }
    payload["domain_signals"] = {name: {"level": "unknown", "rationale": "", "evidence_status": "insufficient_information", "source_ids": []}
                                 for name in ("technical_complexity", "regulatory_exposure", "operational_complexity", "problem_clarity")}
    payload["quality_metadata"] = {"overall_confidence_level": "unknown", "evidence_coverage": "unknown",
                                    "missing_information": [], "assumptions": [], "research_limitations": [], "sources": []}
    with pytest.raises(ValueError, match="source"):
        MarketAnalysisV2.model_validate(payload)


def test_market_v2_rejects_unsourced_numeric_growth():
    payload = _valid_market_payload()
    payload.update({"schema_version": "2.0", "project_id": 1, "generated_at": "2026-12-01T00:00:00Z",
                    "model": "test", "research_status": "partial"})
    payload["market_analysis"]["growth_trends"]["yearly_series"] = [{
        "year": 2024, "classification": "historical_actual", "market_size": 100,
        "currency": "USD", "growth_rate_pct": 5, "source_ids": [],
    }]
    with pytest.raises(ValueError, match="Numeric growth observations require source references"):
        MarketAnalysisV2.model_validate(payload)


def _valid_market_payload():
    return {
        "market_analysis": {"summary": "", "target_market_description": "",
            "market_size": {"tam": None, "sam": None, "som": None, "cagr_pct": None},
            "growth_trends": {"trend_direction": "unknown", "yearly_series": [], "summary": ""},
            "opportunities": [], "challenges": [], "data_date_range": {"start_year": None, "end_year": None}},
        "competitor_analysis": {"status": "partial", "status_reason": "Limited evidence", "saturation_level": "unknown",
            "competitors": [], "comparisons": [], "differentiation_assessment": {"level": "unknown", "rationale": "",
                "source_ids": [], "evidence_status": "insufficient_information"}},
        "domain_signals": {name: {"level": "unknown", "rationale": "", "evidence_status": "insufficient_information", "source_ids": []}
            for name in ("technical_complexity", "regulatory_exposure", "operational_complexity", "problem_clarity")},
        "quality_metadata": {"overall_confidence_level": "low", "evidence_coverage": "low", "missing_information": [],
            "assumptions": [], "research_limitations": [], "sources": [{"source_id": "S1", "title": "Report",
                "publisher": "Example", "url": "https://example.org/report", "accessed_at": "2026-12-01T00:00:00Z",
                "supporting_excerpt": "Market evidence."}]},
    }


def _model_market_response(**overrides):
    """Model output in the MARKET_ANALYSIS_SCHEMA shape."""
    response = {
        "summary": "Clinics lack reliable power.", "target_market_description": "Rural clinics buying storage.",
        "market_sizing": {"geography": "India", "currency": "INR", "customer_unit": "clinics",
                          "total_potential_customers": None, "annual_revenue_per_customer": None,
                          "serviceable_share_pct": None, "obtainable_share_pct": None, "assumptions": []},
        "growth": {"trend_direction": "unknown", "summary": ""},
        "opportunities": [], "challenges": [], "competitors": [],
        "saturation_level": "unknown", "differentiation": {"level": "unknown", "rationale": ""},
        "domain_signals": {name: {"level": "unknown", "rationale": ""} for name in (
            "technical_complexity", "regulatory_exposure", "operational_complexity", "problem_clarity")},
        "assumptions": [], "missing_information": [],
    }
    response.update(overrides)
    return response


def _fake_client(*texts):
    class Models:
        def __init__(self):
            self.calls = []
        def generate_content(self, **kwargs):
            self.calls.append(kwargs)
            text = texts[min(len(self.calls), len(texts)) - 1]
            return SimpleNamespace(text=text if isinstance(text, str) else __import__("json").dumps(text))
    return SimpleNamespace(models=Models())


def test_market_generation_is_ungrounded_and_preserves_project_facts(monkeypatch):
    monkeypatch.delenv("GEMINI_ENABLE_SEARCH", raising=False)
    client = _fake_client(_model_market_response(competitors=[
        {"name": "Suggested Co", "competitor_type": "INDIRECT", "product_or_service": "Diesel generators",
         "positioning": "Default backup power"}]))
    monkeypatch.setattr(gemini_service, "get_client", lambda: client)
    project = SimpleNamespace(project_name="Solar storage", industry="Energy", problem_being_solved="Intermittent power",
                              proposed_solution="Battery storage", target_customers="Rural clinics",
                              business_model="Not known yet", known_competitors=["Submitted Co"])
    result = gemini_service.generate_market_analysis_v2(project, 8)
    config = client.models.calls[0]["config"].model_dump(exclude_none=True)
    assert "tools" not in config and config["response_json_schema"] == gemini_service.MARKET_ANALYSIS_SCHEMA
    assert config["temperature"] == 0
    assert "Not known yet" not in client.models.calls[0]["contents"]
    assert result.research_status == "ungrounded"
    assert result.quality_metadata.sources == []
    assert result.quality_metadata.overall_confidence_level == "low"
    assert result.market_analysis.market_size.tam is None
    assert result.market_analysis.growth_trends.trend_direction == "unknown"
    assert result.competitor_analysis.status == "partial"
    assert result.competitor_analysis.competitors[0].competitor_type == "INDIRECT"
    assert result.competitor_analysis.competitors[0].verification_status == "unverified"
    assert result.competitor_analysis.user_provided_competitors == ["Submitted Co"]
    assert "no external research was performed" in " ".join(result.quality_metadata.research_limitations).lower()


def _estimated_market_response():
    return _model_market_response(
        growth={"trend_direction": "moderate_growth", "summary": "Demand is rising.", "cagr_pct": 12,
                "cagr_period": "2024-2029", "source_ids": ["S9"]},
        competitors=[{"name": "Known Company", "competitor_type": "DIRECT", "product_or_service": "Clinic software",
                      "positioning": "Mid-market", "source_ids": ["S9"]}],
        saturation_level="moderate",
        differentiation={"level": "moderate", "rationale": "Distinct workflow."},
        domain_signals={name: {"level": level, "rationale": "Model knowledge estimate."}
                        for name, level in (("technical_complexity", "medium"), ("regulatory_exposure", "low"),
                                            ("operational_complexity", "medium"), ("problem_clarity", "high"))},
    )


def test_market_generation_uses_one_call_for_unverified_estimates(monkeypatch):
    monkeypatch.delenv("GEMINI_ENABLE_SEARCH", raising=False)
    client = _fake_client(_estimated_market_response())
    monkeypatch.setattr(gemini_service, "get_client", lambda: client)
    result = gemini_service.generate_market_analysis_v2(SimpleNamespace(location="India", known_competitors=["User Co"]), 9)
    assert len(client.models.calls) == 1 and result.quality_metadata.sources == []
    assert result.research_status == "ungrounded" and result.quality_metadata.overall_confidence_level == "low"
    competitor = result.competitor_analysis.competitors[0]
    assert competitor.verification_status == "unverified" and competitor.source_ids == []
    assert competitor.market_share_pct is None
    assert result.competitor_analysis.user_provided_competitors == ["User Co"]
    assert result.competitor_analysis.saturation_evidence_status == "estimate"
    assert result.market_analysis.growth_trends.evidence_status == "estimate"
    assert result.market_analysis.market_size.cagr_pct is None  # S9 is not a registered source
    assert result.domain_signals.technical_complexity.evidence_status == "estimate"


def test_ungrounded_estimates_now_produce_risk_and_success_scores(monkeypatch):
    """Regression: ungrounded analysis used to cap risk coverage at 40% so nothing was scored."""
    monkeypatch.delenv("GEMINI_ENABLE_SEARCH", raising=False)
    monkeypatch.setattr(gemini_service, "get_client", lambda: _fake_client(_estimated_market_response()))
    project = SimpleNamespace(id=9, project_type="Startup", runway_months=18, target_launch_months=6,
                              current_stage="MVP", team_size=2, team_roles_covered=["Engineering", "Domain"],
                              founder_commitment="Full-time", competitors_status="unknown", known_competitors=[])
    market = gemini_service.generate_market_analysis_v2(project, 9).model_dump(mode="json")
    monkeypatch.setattr(assessment_service, "generate_swot_v2", lambda *_: {q: [] for q in ("strengths", "weaknesses", "opportunities", "threats")})
    assessment = assessment_service.build_assessment_v2(project, market)
    assert assessment.risk_assessment.scoring_coverage_pct == 100
    assert assessment.risk_assessment.overall_risk_score is not None
    assert assessment.feasibility.feasibility_score is not None
    assert assessment.success_prediction.success_probability is not None


def test_one_bad_field_is_dropped_without_emptying_the_analysis(monkeypatch):
    monkeypatch.delenv("GEMINI_ENABLE_SEARCH", raising=False)
    response = _estimated_market_response()
    response["saturation_level"] = "very crowded"
    response["opportunities"] = ["plain string", {"title": "Clinic chains", "description": "Bulk buyers."}, {"title": ""}]
    response["domain_signals"]["regulatory_exposure"] = {"level": "extreme", "rationale": "x"}
    response["competitors"].append({"competitor_type": "DIRECT"})
    monkeypatch.setattr(gemini_service, "get_client", lambda: _fake_client(response))
    result = gemini_service.generate_market_analysis_v2(SimpleNamespace(industry="Health"), 3)
    assert result.research_status == "ungrounded"
    assert result.competitor_analysis.saturation_level == "unknown"
    assert [item.title for item in result.market_analysis.opportunities] == ["Clinic chains"]
    assert result.domain_signals.regulatory_exposure.level == "unknown"
    assert result.domain_signals.technical_complexity.level == "medium"
    assert [item.name for item in result.competitor_analysis.competitors] == ["Known Company"]
    assert result.market_analysis.summary == "Clinics lack reliable power."


def test_market_schema_rejects_nonexistent_source_ids():
    payload = _valid_market_payload()
    payload["domain_signals"]["technical_complexity"] = {
        "level": "high", "rationale": "Sourced classification.",
        "evidence_status": "source_verified", "source_ids": ["NOT-IN-RESULT"],
    }
    payload.update({"schema_version": "2.0", "project_id": 8,
                    "generated_at": "2026-12-01T00:00:00Z", "model": "test",
                    "research_status": "partial"})
    with pytest.raises(ValueError, match="Unknown source reference"):
        MarketAnalysisV2.model_validate(payload)


def test_grounding_excerpts_are_assigned_to_their_candidate_source():
    response = SimpleNamespace(candidates=[
        SimpleNamespace(grounding_metadata=SimpleNamespace(
            grounding_chunks=[SimpleNamespace(web=SimpleNamespace(uri="https://example.org/one", title="One"))],
            grounding_supports=[SimpleNamespace(grounding_chunk_indices=[0], segment=SimpleNamespace(text="Evidence for one"))],
        )),
        SimpleNamespace(grounding_metadata=SimpleNamespace(
            grounding_chunks=[SimpleNamespace(web=SimpleNamespace(uri="https://example.org/two", title="Two"))],
            grounding_supports=[SimpleNamespace(grounding_chunk_indices=[0], segment=SimpleNamespace(text="Evidence for two"))],
        )),
    ])
    sources, _ = gemini_service.extract_grounding_sources(response)
    by_url = {source["url"]: source["supporting_excerpt"] for source in sources}
    assert by_url["https://example.org/one"] == "Evidence for one"
    assert by_url["https://example.org/two"] == "Evidence for two"


def test_evidence_findings_require_sources_only_when_source_verified():
    from backend.services.ai_models import CompetitorComparison, EvidenceFinding

    with pytest.raises(ValueError, match="source"):
        EvidenceFinding(title="Market opportunity", description="External estimate", evidence_status="source_verified")
    assert EvidenceFinding(title="Market opportunity", description="AI judgment", evidence_status="estimate").source_ids == []
    unsupported = EvidenceFinding(title="Market opportunity", description="Not established",
                                  evidence_status="insufficient_information")
    assert unsupported.source_ids == []
    with pytest.raises(ValueError, match="source"):
        CompetitorComparison(dimension="price", description="Sourced comparison")


def test_domain_signal_validation_accepts_supported_and_evidence_free_unknown():
    from backend.services.ai_models import DomainSignal

    supported = DomainSignal(level="medium", rationale="Source describes technical integration.",
                             evidence_status="source_verified", source_ids=["S1"])
    unknown = DomainSignal(level="unknown", evidence_status="insufficient_information")
    assert supported.level == "medium"
    assert unknown.rationale == "" and unknown.source_ids == []


@pytest.mark.parametrize("rationale", [None, "", "   "])
def test_classified_domain_signal_requires_a_rationale(rationale):
    from backend.services.ai_models import DomainSignal

    kwargs = {"level": "high", "evidence_status": "user_provided"}
    if rationale is not None:
        kwargs["rationale"] = rationale
    with pytest.raises(ValueError, match="rationale"):
        DomainSignal(**kwargs)


def test_domain_signal_rejects_invalid_level_and_unsourced_verified_status():
    from backend.services.ai_models import DomainSignal

    with pytest.raises(ValueError):
        DomainSignal(level="extreme", rationale="Unsupported level", evidence_status="user_provided")
    with pytest.raises(ValueError, match="source"):
        DomainSignal(level="high", rationale="Sourced claim", evidence_status="source_verified")


def test_domain_signal_unknown_partial_state_allows_other_signals_to_be_verified():
    payload = _valid_market_payload()
    payload.update({"schema_version": "2.0", "project_id": 1, "generated_at": "2026-12-01T00:00:00Z",
                    "model": "test", "research_status": "partial"})
    payload["domain_signals"]["technical_complexity"] = {
        "level": "high", "rationale": "Source describes high integration complexity.",
        "evidence_status": "source_verified", "source_ids": ["S1"],
    }
    result = MarketAnalysisV2.model_validate(payload)
    assert result.domain_signals.technical_complexity.level == "high"
    assert result.domain_signals.regulatory_exposure.level == "unknown"
    assert result.market_analysis.market_size.tam is None


def test_sourced_qualitative_estimate_is_preserved_with_its_registry_reference():
    payload = _valid_market_payload()
    payload.update({"schema_version": "2.0", "project_id": 1, "generated_at": "2026-12-01T00:00:00Z",
                    "model": "test", "research_status": "partial"})
    payload["market_analysis"]["opportunities"] = [{
        "title": "Potential opportunity", "description": "Estimated demand signal",
        "evidence_status": "estimate", "source_ids": ["S1"],
    }]
    result = MarketAnalysisV2.model_validate(payload)
    assert result.market_analysis.opportunities[0].evidence_status == "estimate"
    assert result.market_analysis.opportunities[0].source_ids == ["S1"]


def test_growth_direction_and_saturation_require_sourced_context():
    from backend.services.ai_models import CompetitorAnalysisV2, GrowthTrendsV2

    with pytest.raises(ValueError, match="require evidence status"):
        GrowthTrendsV2(trend_direction="high_growth")
    assert GrowthTrendsV2(trend_direction="high_growth", evidence_status="estimate").trend_direction == "high_growth"
    with pytest.raises(ValueError, match="source_verified growth trends require"):
        GrowthTrendsV2(trend_direction="high_growth", evidence_status="source_verified")
    with pytest.raises(ValueError, match="require evidence status"):
        CompetitorAnalysisV2(status="found", saturation_level="high")
    assert CompetitorAnalysisV2(saturation_level="high", saturation_evidence_status="estimate").saturation_level == "high"


def test_estimated_market_inputs_score_market_and_competitive_advantage():
    project = SimpleNamespace(runway_months=12, target_launch_months=6, current_stage="MVP", team_size=2,
                              founder_commitment="Full-time", team_roles_covered=["Engineering"])
    market = {"schema_version": "2.0",
        "competitor_analysis": {"status": "insufficient", "saturation_level": "moderate",
            "saturation_evidence_status": "estimate", "competitors": [],
            "differentiation_assessment": {"level": "moderate", "rationale": "Distinct workflow.",
                "evidence_status": "estimate", "source_ids": []}},
        "market_analysis": {"growth_trends": {"trend_direction": "moderate_growth", "evidence_status": "estimate", "yearly_series": []}},
        "domain_signals": {
            "technical_complexity": {"level": "medium", "rationale": "Several integrations.", "evidence_status": "estimate"},
            "regulatory_exposure": {"level": "low", "rationale": "Limited regulation.", "evidence_status": "estimate"},
            "operational_complexity": {"level": "medium", "rationale": "Moderate delivery.", "evidence_status": "estimate"},
            "problem_clarity": {"level": "high", "rationale": "Clear need.", "evidence_status": "estimate"},
        }}
    risk = feasibility.calculate_risk_v2(project, market)
    feasible = feasibility.calculate_feasibility_v2(project, market)
    assert risk.categories["market"].score == 43 and risk.categories["market"].basis == "estimated"
    assert risk.scoring_coverage_pct == 100
    assert feasible.assessment_metrics["competitive_advantage"].score == 55


def test_model_competitors_and_user_competitors_stay_separate():
    from backend.services.ai_models import CompetitorAnalysisV2
    market = CompetitorAnalysisV2(status="partial", competitors=[{"name": "AI suggestion", "competitor_type": "DIRECT"}],
                                  user_provided_competitors=["User company"])
    assert market.competitors[0].verification_status == "unverified"
    assert market.user_provided_competitors == ["User company"]


def test_estimated_domain_signal_can_be_unreferenced_but_unknown_ids_are_rejected():
    from backend.services.ai_models import DomainSignal

    assert DomainSignal(level="medium", rationale="Estimated regulatory exposure.", evidence_status="estimate").level == "medium"
    payload = _valid_market_payload()
    payload.update({"schema_version": "2.0", "project_id": 1, "generated_at": "2026-12-01T00:00:00Z",
                    "model": "test", "research_status": "partial"})
    payload["domain_signals"]["technical_complexity"] = {
        "level": "medium", "rationale": "Estimated from retrieved evidence.",
        "evidence_status": "estimate", "source_ids": ["MISSING"],
    }
    with pytest.raises(ValueError, match="Unknown source reference"):
        MarketAnalysisV2.model_validate(payload)


def test_estimated_signals_score_technical_operational_and_success_index():
    project = SimpleNamespace(runway_months=12, target_launch_months=6, current_stage="MVP", team_size=2,
                              founder_commitment="Full-time", team_roles_covered=["Engineering"],
                              competitors_status="unknown")
    market = {"schema_version": "2.0", "domain_signals": {
        "technical_complexity": {"level": "medium", "rationale": "Several integrations.", "evidence_status": "estimate"},
        "regulatory_exposure": {"level": "low", "rationale": "Limited regulation expected.", "evidence_status": "estimate"},
        "operational_complexity": {"level": "medium", "rationale": "Moderate delivery effort.", "evidence_status": "estimate"},
        "problem_clarity": {"level": "high", "rationale": "Clear user need.", "evidence_status": "estimate"},
    }}
    risk = feasibility.calculate_risk_v2(project, market)
    feasible = feasibility.calculate_feasibility_v2(project, market)
    prediction = feasibility.calculate_success_prediction(risk, feasible)
    assert risk.categories["technical"].score == 50 and risk.categories["technical"].basis == "estimated"
    assert risk.categories["operational"].score == 35 and risk.categories["operational"].basis == "estimated"
    assert risk.scoring_coverage_pct == 75 and risk.overall_risk_score is not None
    assert feasible.feasibility_score is not None and prediction.success_probability is not None


def test_supported_historical_and_forecast_observations_remain_distinct():
    from backend.services.ai_models import GrowthObservation

    actual = GrowthObservation(year=2023, classification="historical_actual", source_ids=["S1"])
    forecast = GrowthObservation(year=2026, classification="forecast", source_ids=["S1"])
    assert actual.classification == "historical_actual"
    assert forecast.classification == "forecast"


def test_ungrounded_analysis_persists_without_fabricated_sources(monkeypatch):
    class Models:
        def generate_content(self, **kwargs):
            payload = _valid_market_payload()
            payload["market_analysis"]["market_summary"] = "AI-generated from project inputs; unverified."
            return SimpleNamespace(text=__import__("json").dumps(payload))
    monkeypatch.setattr(gemini_service, "get_client", lambda: SimpleNamespace(models=Models()))
    result = gemini_service.generate_market_analysis_v2(SimpleNamespace(industry="Energy"), 2)
    assert result.research_status == "ungrounded"
    assert result.quality_metadata.sources == []
    assert result.competitor_analysis.status == "insufficient"


def test_invalid_market_model_output_is_retried_once_then_unavailable(monkeypatch):
    monkeypatch.delenv("GEMINI_ENABLE_SEARCH", raising=False)
    client = _fake_client("not json", '{"summary": ')
    monkeypatch.setattr(gemini_service, "get_client", lambda: client)
    result = gemini_service.generate_market_analysis_v2(SimpleNamespace(industry="Energy", known_competitors=["A"]), 1)
    assert len(client.models.calls) == 2
    assert result.research_status == "unavailable" and result.market_analysis.summary == ""
    assert result.competitor_analysis.user_provided_competitors == ["A"]
    assert any("invalid" in item.lower() for item in result.quality_metadata.research_limitations)


def test_invalid_json_then_valid_json_recovers(monkeypatch):
    monkeypatch.delenv("GEMINI_ENABLE_SEARCH", raising=False)
    client = _fake_client("```", _estimated_market_response())
    monkeypatch.setattr(gemini_service, "get_client", lambda: client)
    result = gemini_service.generate_market_analysis_v2(SimpleNamespace(industry="Energy"), 1)
    assert len(client.models.calls) == 2 and result.research_status == "ungrounded"


def test_search_failure_falls_back_to_model_only_analysis(monkeypatch):
    monkeypatch.setenv("GEMINI_ENABLE_SEARCH", "true")
    monkeypatch.setattr(gemini_service, "_research_with_search",
                        lambda *_: (_ for _ in ()).throw(APIError(429, {"status": "RESOURCE_EXHAUSTED"})))
    monkeypatch.setattr(gemini_service, "get_client", lambda: _fake_client(_estimated_market_response()))
    result = gemini_service.generate_market_analysis_v2(SimpleNamespace(industry="Energy"), 1)
    assert result.research_status == "ungrounded"
    assert any("search research was unavailable" in item.lower() for item in result.quality_metadata.research_limitations)


def test_market_size_is_computed_bottom_up_from_model_inputs():
    limitations = []
    raw = {"market_sizing": {"geography": "India", "currency": "inr", "customer_unit": "clinics",
                             "total_potential_customers": 1000, "annual_revenue_per_customer": 12000,
                             "serviceable_share_pct": 40, "obtainable_share_pct": 5, "assumptions": ["Private clinics only"]}}
    size = gemini_service._market_size(raw, [], limitations)
    assert size["tam"]["value"] == 12_000_000 and size["sam"]["value"] == 4_800_000 and size["som"]["value"] == 240_000
    assert size["tam"]["currency"] == "INR" and "value_usd" not in size["tam"]
    assert size["tam"]["evidence_status"] == "estimate" and size["tam"]["confidence_level"] == "low"
    assert "1,000 clinics x 12,000 INR" in size["tam"]["methodology"]
    assert "Private clinics only" in size["tam"]["limitations"]
    usd = gemini_service._market_size({"market_sizing": {**raw["market_sizing"], "currency": "USD"}}, [], [])
    assert usd["som"]["value_usd"] == 240_000


def test_market_size_needs_customers_price_and_currency():
    limitations = []
    raw = {"market_sizing": {"currency": "USD", "total_potential_customers": 1000, "annual_revenue_per_customer": None}}
    size = gemini_service._market_size(raw, [], limitations)
    assert size["tam"] is None and size["sam"] is None and size["som"] is None
    assert any("not estimated" in item for item in limitations)
    partial = gemini_service._market_size({"market_sizing": {"currency": "USD", "total_potential_customers": 10,
                                                             "annual_revenue_per_customer": 100,
                                                             "serviceable_share_pct": None}}, [], [])
    assert partial["tam"]["value"] == 1000 and partial["sam"] is None and partial["som"] is None


def test_market_estimate_allows_unreferenced_estimates_and_low_high_bounds():
    from backend.services.ai_models import MarketEstimate
    estimate = MarketEstimate(value=50, value_low=40, value_high=60, currency="INR",
                              methodology="target customers x yearly price x adoption share",
                              evidence_status="estimate")
    assert estimate.value_low == 40 and estimate.source_ids == []


def test_market_size_guard_nulls_invalid_values_without_raising():
    raw = {"market_analysis": {"market_size": {
        "tam": {"value": 100, "currency": "USD", "methodology": "bottom-up", "evidence_status": "estimate"},
        "sam": {"value": 50, "currency": "USD", "methodology": "bottom-up", "evidence_status": "estimate"},
        "som": {"value": 20, "currency": "USD", "methodology": "bottom-up", "evidence_status": "estimate"},
        "cagr_pct": 45, "cagr_period": None,
    }}}
    limitations = gemini_service._guard_market_size(raw)
    assert raw["market_analysis"]["market_size"]["som"]["value"] is None
    assert raw["market_analysis"]["market_size"]["cagr_pct"] is None
    assert len(limitations) == 2


def test_unregistered_source_ids_become_estimates_and_cagr_is_dropped():
    sources = [{"source_id": "S1", "supporting_excerpt": "Clinic demand grew."}, {"source_id": "S2", "supporting_excerpt": ""}]
    findings = gemini_service._findings([{"title": "A", "description": "", "source_ids": ["S1", "FAKE"]},
                                         {"title": "B", "description": "", "source_ids": ["S2"]}], sources)
    assert findings[0]["evidence_status"] == "source_verified" and findings[0]["source_ids"] == ["S1"]
    assert findings[1]["evidence_status"] == "estimate" and findings[1]["source_ids"] == []
    limitations = []
    raw = {"market_sizing": {"currency": "USD", "total_potential_customers": 10, "annual_revenue_per_customer": 100},
           "growth": {"cagr_pct": 12, "cagr_period": "2024-2029", "source_ids": ["FAKE"]}}
    assert gemini_service._market_size(raw, sources, limitations)["cagr_pct"] is None
    assert any("CAGR omitted" in item for item in limitations)


def test_scoring_missing_new_inputs_stays_unknown():
    project = SimpleNamespace(project_type="Startup", budget=1000, budget_currency="USD", runway_months=None)
    result = feasibility.calculate_risk_v2(project, None)
    feasible = feasibility.calculate_feasibility_v2(project, None)
    assert result.overall_risk_score is None
    assert result.categories["financial"].score is None
    assert "target_launch_months" in result.categories["financial"].missing_information
    assert {"current_stage", "team_size", "founder_commitment"} <= set(result.categories["execution"].missing_information)
    assert {"team_size", "team_roles_covered", "founder_commitment"} <= set(
        feasible.assessment_metrics["team_capability"].missing_information
    )


def test_missing_runway_and_launch_fields_are_reported_individually():
    project = SimpleNamespace(runway_months=12, target_launch_months=None)
    risk = feasibility.calculate_risk_v2(project, None)
    feasible = feasibility.calculate_feasibility_v2(project, None)
    assert risk.categories["financial"].missing_information == [
        "target_launch_months", "secured funding / operating-cost evidence"
    ]
    assert feasible.assessment_metrics["financial_sustainability"].missing_information == [
        "target_launch_months", "secured funding, burn rate and costs"
    ]
    assert feasible.assessment_metrics["resource_availability"].missing_information[0] == "target_launch_months"


def test_risk_output_does_not_add_contract_external_aggregate_fields():
    result = feasibility.calculate_risk_v2(SimpleNamespace(), None)
    assert "aggregation_note" not in result.model_dump()


def test_risk_and_feasibility_aggregate_when_contract_inputs_support_coverage():
    project = SimpleNamespace(
        project_type="Startup", budget=5000, budget_currency="USD", runway_months=18,
        target_launch_months=6, current_stage="MVP", team_size=4,
        team_roles_covered=["Engineering", "Domain", "Sales/Marketing", "Operations"],
        founder_commitment="Full-time", business_model="SaaS",
        problem_being_solved="A clear customer problem", proposed_solution="A described solution",
    )
    market = {
        "schema_version": "2.0",
        "competitor_analysis": {"status": "found", "saturation_level": "moderate",
                                "competitors": [{"verification_status": "verified", "source_ids": ["s1"]}],
                                "differentiation_assessment": {"level": "strong", "source_ids": ["s1"]}},
        "domain_signals": {
            "technical_complexity": {"level": "medium", "evidence_status": "source_verified", "source_ids": ["s1"]},
            "regulatory_exposure": {"level": "low", "evidence_status": "source_verified", "source_ids": ["s1"]},
            "operational_complexity": {"level": "medium", "evidence_status": "source_verified", "source_ids": ["s1"]},
            "problem_clarity": {"level": "high", "evidence_status": "user_provided", "source_ids": []},
        },
        "market_analysis": {"growth_trends": {"trend_direction": "moderate_growth"}},
    }
    risk = feasibility.calculate_risk_v2(project, market)
    feasible = feasibility.calculate_feasibility_v2(project, market)
    assert risk.overall_risk_score is not None
    assert risk.scoring_coverage_pct >= 70
    assert feasible.feasibility_score is not None
    assert feasible.scoring_coverage_pct >= 75
    prediction = feasibility.calculate_success_prediction(risk, feasible)
    assert 5 <= prediction.success_probability <= 95
    assert prediction.calibrated is False


def test_market_queries_use_available_project_context():
    project = SimpleNamespace(industry="Energy", target_customers="B2B", geographic_scope="National",
                              location="India", problem_being_solved="Storage", proposed_solution="Battery",
                              business_model="Hardware")
    queries = gemini_service.build_research_queries(project)
    assert len(queries) >= 2
    assert any("India" in query for query in queries)


def test_assessment_requires_completed_compatible_v2():
    project = Project(project_name="Needs analysis")
    with pytest.raises(assessment_service.MarketAnalysisPrerequisiteError, match="completed MarketAnalysisV2"):
        assessment_service.build_assessment_v2(project, None)


def test_assessment_rejects_legacy_v1_market_row():
    project = Project(project_name="Legacy")
    with pytest.raises(assessment_service.MarketAnalysisPrerequisiteError, match="not compatible with schema version 2.0"):
        assessment_service.build_assessment_v2(project, {"market_analysis": {}})


def test_three_feasibility_metrics_can_pass_coverage_without_team(monkeypatch):
    project = SimpleNamespace(
        id=4, project_type="Startup", runway_months=18, target_launch_months=6,
        team_size=None, team_roles_covered=None, founder_commitment=None,
        competitors_status="unknown", known_competitors=[],
    )
    # Market retrieval contract supplies a sourced differentiator. Team is the only omitted metric.
    monkeypatch.setattr(assessment_service, "generate_swot_v2", lambda *_: {"strengths": [], "weaknesses": [], "opportunities": [], "threats": []})
    market = _valid_market_payload()
    market.update({"schema_version": "2.0", "project_id": 4, "generated_at": "2026-12-01T12:00:00Z", "model": "mock", "research_status": "partial"})
    market["competitor_analysis"].update({"status": "found", "differentiation_assessment": {"level": "moderate", "rationale": "Sourced", "source_ids": ["S1"], "evidence_status": "source_verified"}})
    result = assessment_service.build_assessment_v2(project, market)
    assert result.feasibility.feasibility_score is not None
    assert result.feasibility.scoring_coverage_pct == 75
    assert result.feasibility.assessment_metrics["team_capability"].score is None
    assert "team_capability" in result.feasibility.aggregation_note


def test_assessment_accepts_ungrounded_analysis_but_retains_limits(monkeypatch):
    project = SimpleNamespace(id=4, project_type="Startup", runway_months=18, target_launch_months=6,
                              current_stage="MVP", team_size=2, team_roles_covered=["Engineering"],
                              founder_commitment="Full-time", competitors_status="unknown", known_competitors=[])
    monkeypatch.setattr(assessment_service, "generate_swot_v2", lambda *_: {"strengths": [], "weaknesses": [], "opportunities": [], "threats": []})
    market = _valid_market_payload()
    market.update({"schema_version": "2.0", "project_id": 4, "generated_at": "2026-12-01T12:00:00Z",
                   "model": "mock", "research_status": "ungrounded"})
    market["quality_metadata"].update({"sources": [], "research_limitations": ["AI-generated project summary; unverified."],
                                        "missing_information": ["Market size"]})
    result = assessment_service.build_assessment_v2(project, market)
    assert result.assessment_metadata.evidence_coverage == "low"
    assert result.missing_information and "Market size" in result.missing_information
    assert any("unverified" in item.lower() for item in result.limitations)
    assert result.risk_assessment.categories["market"].score is None


def test_assessment_keeps_insufficient_dimensions_unscored_for_ungrounded_analysis(monkeypatch):
    project = SimpleNamespace(id=4, project_type="Startup", runway_months=None, target_launch_months=None,
                              current_stage=None, team_size=None, team_roles_covered=None,
                              founder_commitment=None, competitors_status="unknown", known_competitors=[])
    monkeypatch.setattr(assessment_service, "generate_swot_v2", lambda *_: {"strengths": [], "weaknesses": [], "opportunities": [], "threats": []})
    market = _valid_market_payload()
    market.update({"schema_version": "2.0", "project_id": 4, "generated_at": "2026-12-01T12:00:00Z",
                   "model": "mock", "research_status": "ungrounded"})
    market["quality_metadata"].update({"sources": [], "research_limitations": ["Ungrounded"], "missing_information": []})
    result = assessment_service.build_assessment_v2(project, market)
    assert result.risk_assessment.overall_risk_score is None
    assert result.feasibility.feasibility_score is None
    assert result.success_prediction.success_probability is None


def test_success_index_stays_null_when_aggregate_coverage_fails():
    project = SimpleNamespace(project_type="Startup")
    risk = feasibility.calculate_risk_v2(project, None)
    feasible = feasibility.calculate_feasibility_v2(project, None)
    result = feasibility.calculate_success_prediction(risk, feasible)
    assert result.success_probability is None
    assert result.interpretation == "heuristic_not_calibrated_probability"


def test_execution_does_not_score_unverified_problem_clarity():
    project = SimpleNamespace(current_stage="MVP", team_size=2, founder_commitment="Full-time")
    market = {"schema_version": "2.0", "domain_signals": {
        "problem_clarity": {"level": "high", "evidence_status": "insufficient_information", "source_ids": []}
    }}
    result = feasibility.calculate_risk_v2(project, market)
    assert result.categories["execution"].score == 42
    assert "problem_clarity signal" in result.categories["execution"].missing_information
    assert result.categories["execution"].status == "partially_assessed"


def test_all_risk_categories_use_documented_deterministic_mappings():
    project = SimpleNamespace(
        runway_months=12, target_launch_months=6, current_stage="Idea",
        founder_commitment="Full-time", team_size=1,
    )
    market = {"schema_version": "2.0",
        "competitor_analysis": {"status": "found", "saturation_level": "low",
            "competitors": [{"verification_status": "verified", "source_ids": ["s1"]}]},
        "market_analysis": {"growth_trends": {"trend_direction": "high_growth", "yearly_series": [{"source_ids": ["s1"]}]}},
        "domain_signals": {
            "technical_complexity": {"level": "high", "evidence_status": "source_verified", "source_ids": ["s1"]},
            "regulatory_exposure": {"level": "low", "evidence_status": "source_verified", "source_ids": ["s1"]},
            "operational_complexity": {"level": "high", "evidence_status": "source_verified", "source_ids": ["s1"]},
            "problem_clarity": {"level": "high", "evidence_status": "user_provided", "source_ids": []},
        }}
    result = feasibility.calculate_risk_v2(project, market)
    assert {key: item.score for key, item in result.categories.items()} == {
        "financial": 25, "market": 23, "technical": 80, "operational": 50, "execution": 50,
    }


def test_feasibility_metric_mappings_and_below_threshold_aggregate():
    project = SimpleNamespace(runway_months=12, target_launch_months=6, team_size=2,
                              team_roles_covered=["Engineering", "Domain"], founder_commitment="Full-time")
    market = {"schema_version": "2.0", "competitor_analysis": {
        "status": "found", "differentiation_assessment": {"level": "strong", "source_ids": ["s1"]}
    }}
    result = feasibility.calculate_feasibility_v2(project, market)
    assert result.assessment_metrics["financial_sustainability"].score == 75
    assert result.assessment_metrics["team_capability"].score == 63
    assert result.assessment_metrics["competitive_advantage"].score == 80
    assert result.assessment_metrics["resource_availability"].score == 63
    assert result.feasibility_score is not None

    project.runway_months = None
    sparse = feasibility.calculate_feasibility_v2(project, market)
    assert sparse.feasibility_score is None
    assert sparse.scoring_coverage_pct == 70


def test_runway_shorter_than_launch_is_high_risk_and_budget_is_not_used_as_funds():
    project = SimpleNamespace(runway_months=2, target_launch_months=6, budget=1_000_000,
                              budget_currency="USD", budget_status="available")
    risk = feasibility.calculate_risk_v2(project, None)
    feasible = feasibility.calculate_feasibility_v2(project, None)
    assert risk.categories["financial"].score == 90
    assert feasible.assessment_metrics["financial_sustainability"].score == 10


def test_user_competitor_conflict_requires_sourced_research():
    project = SimpleNamespace(competitors_status="none")
    no_sources = {"schema_version": "2.0", "competitor_analysis": {
        "status": "found", "competitors": [{"verification_status": "verified", "source_ids": []}]
    }}
    sourced = {"schema_version": "2.0", "competitor_analysis": {
        "status": "found", "competitors": [{"verification_status": "verified", "source_ids": ["S1"]}]
    }}
    assert feasibility.calculate_risk_v2(project, no_sources).categories["market"].score is None
    result = feasibility.calculate_risk_v2(project, sourced).categories["market"]
    assert result.score == 75
    assert result.evidence_refs == ["S1"]


def test_swot_v2_uses_valid_market_source_references(monkeypatch):
    from backend.services import swot as swot_service

    points = [{"text": f"Project detail {index}", "evidence_refs": ["S1"], "evidence_status": "source_verified"}
              for index in range(3)]
    response = {name: points for name in ("strengths", "weaknesses", "opportunities", "threats")}
    class Models:
        def generate_content(self, **kwargs):
            assert "S1" in kwargs["contents"]
            return SimpleNamespace(text=__import__("json").dumps(response))
    monkeypatch.setattr(swot_service, "get_client", lambda: SimpleNamespace(models=Models()))
    market = _valid_market_payload()
    market["schema_version"] = "2.0"
    result = swot_service.generate_swot_v2(SimpleNamespace(project_name="Example"), market)
    assert result["threats"][0]["evidence_refs"] == ["S1"]


def test_swot_v2_downgrades_source_verified_points_without_refs(monkeypatch):
    from backend.services import swot as swot_service

    point = {"text": "Unsupported claim", "evidence_refs": [], "evidence_status": "source_verified"}
    response = {name: [dict(point) for _ in range(3)] for name in ("strengths", "weaknesses", "opportunities", "threats")}
    class Models:
        def generate_content(self, **kwargs):
            return SimpleNamespace(text=__import__("json").dumps(response))
    monkeypatch.setattr(swot_service, "get_client", lambda: SimpleNamespace(models=Models()))
    result = swot_service.generate_swot_v2(SimpleNamespace(project_name="Example"), _valid_market_payload())
    assert result["threats"][0]["evidence_status"] == "estimate"
    assert result["threats"][0]["evidence_refs"] == []


def test_swot_v2_strips_unknown_refs_and_downgrades_only_the_affected_item(monkeypatch):
    from backend.services import swot as swot_service

    point = {"text": "Claim", "evidence_refs": ["FAKE"], "evidence_status": "source_verified"}
    response = {name: [dict(point) for _ in range(3)] for name in ("strengths", "weaknesses", "opportunities", "threats")}
    class Models:
        def generate_content(self, **kwargs):
            return SimpleNamespace(text=__import__("json").dumps(response))
    monkeypatch.setattr(swot_service, "get_client", lambda: SimpleNamespace(models=Models()))
    result = swot_service.generate_swot_v2(SimpleNamespace(project_name="Example"), _valid_market_payload())
    assert result["threats"][0]["evidence_status"] == "estimate"
    assert result["threats"][0]["evidence_refs"] == []


def test_old_market_and_assessment_json_still_load(monkeypatch):
    from backend.services.ai_models import AssessmentV2
    project = SimpleNamespace(id=4, project_type="Startup", runway_months=18, target_launch_months=6,
                              current_stage="MVP", team_size=2, team_roles_covered=["Engineering"],
                              founder_commitment="Full-time", competitors_status="unknown", known_competitors=[])
    monkeypatch.setattr(assessment_service, "generate_swot_v2", lambda *_: {name: [] for name in ("strengths", "weaknesses", "opportunities", "threats")})
    old_market = _valid_market_payload()
    old_market.update({"schema_version": "2.0", "project_id": 4, "generated_at": "2026-12-01T12:00:00Z", "model": "old", "research_status": "ungrounded"})
    assessment = assessment_service.build_assessment_v2(project, old_market).model_dump(mode="json")
    for category in assessment["risk_assessment"]["categories"].values():
        category.pop("basis", None)
    assert AssessmentV2.model_validate(assessment).schema_version == "2.0"


def test_gemini_client_uses_bounded_server_error_retries(monkeypatch):
    captured = {}
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini_service.genai, "Client", lambda **kwargs: captured.update(kwargs) or kwargs)
    gemini_service._create_client(1000)
    retry = captured["http_options"].retry_options
    assert retry.attempts == 3
    assert retry.http_status_codes == [500, 502, 503]
    assert retry.initial_delay == 0.5 and retry.max_delay == 2.0


def test_assessment_v2_returns_deterministic_result_when_swot_gets_503(monkeypatch):
    project = SimpleNamespace(id=4, project_type="Startup", runway_months=18, target_launch_months=6,
                              current_stage="MVP", team_size=2, team_roles_covered=["Engineering"],
                              founder_commitment="Full-time", competitors_status="unknown", known_competitors=[])
    market = _valid_market_payload()
    market.update({"schema_version": "2.0", "project_id": 4, "generated_at": "2026-12-01T12:00:00Z",
                   "model": "mock", "research_status": "ungrounded"})
    monkeypatch.setattr(assessment_service, "generate_swot_v2", lambda *_: (_ for _ in ()).throw(APIError(503, {"status": "UNAVAILABLE"})))
    result = assessment_service.build_assessment_v2(project, market)
    assert result.swot_analysis["status"] == "unavailable"
    assert all(not result.swot_analysis[name] for name in ("strengths", "weaknesses", "opportunities", "threats"))
    assert result.risk_assessment.categories["financial"].score is not None
    assert any("503" in item and "SWOT" in item for item in result.limitations)


def _assessment_inputs():
    project = SimpleNamespace(id=4, project_type="Startup", runway_months=18, target_launch_months=6,
                              current_stage="MVP", team_size=2, team_roles_covered=["Engineering"],
                              founder_commitment="Full-time", competitors_status="unknown", known_competitors=[])
    market = _valid_market_payload()
    market.update({"schema_version": "2.0", "project_id": 4, "generated_at": "2026-12-01T12:00:00Z",
                   "model": "mock", "research_status": "ungrounded"})
    return project, market


@pytest.mark.parametrize("error, expected", [
    (APIError(429, {"status": "RESOURCE_EXHAUSTED"}), "quota"),
    (TimeoutError("slow"), "timed out"),
    (gemini_service.InvalidModelOutput("bad"), "invalid output"),
    (RuntimeError("network down"), "request to Gemini failed"),
])
def test_assessment_v2_keeps_scores_on_any_swot_failure(monkeypatch, error, expected):
    project, market = _assessment_inputs()
    monkeypatch.setattr(assessment_service, "generate_swot_v2", lambda *_: (_ for _ in ()).throw(error))
    result = assessment_service.build_assessment_v2(project, market)
    assert result.swot_analysis["status"] == "unavailable"
    assert result.risk_assessment.categories["financial"].score is not None
    assert any(expected in item and "SWOT" in item for item in result.limitations)


def test_risk_basis_is_set_for_financial_and_execution_and_factors_are_sorted():
    project, market = _assessment_inputs()
    market["domain_signals"]["problem_clarity"] = {"level": "high", "rationale": "Clear.", "evidence_status": "estimate", "source_ids": []}
    risk = feasibility.calculate_risk_v2(project, market)
    assert risk.categories["financial"].basis == "user_provided"
    assert risk.categories["execution"].basis == "estimated"
    no_clarity = feasibility.calculate_risk_v2(project, _assessment_inputs()[1])
    assert no_clarity.categories["execution"].basis == "user_provided"
    assert feasibility.calculate_risk_v2(SimpleNamespace(), {}).categories["financial"].basis == "unknown"
    by_label = {label: name for name, category in risk.categories.items() for label in category.key_factors}
    scores = [risk.categories[by_label[label]].score for label in risk.key_risk_factors]
    assert scores == sorted(scores, reverse=True)


def _swot_points(count, prefix="Point"):
    return [{"text": f"{prefix} {index}", "evidence_refs": [], "evidence_status": "estimate"} for index in range(count)]


def test_swot_v2_drops_invalid_points_and_cuts_to_five(monkeypatch):
    from backend.services import swot as swot_service

    response = {name: _swot_points(7) for name in ("strengths", "weaknesses", "opportunities", "threats")}
    response["threats"] = _swot_points(3) + ["bare string", {"text": " "}, {"text": "Bad status", "evidence_status": "fact"}]
    client = _fake_client(response)
    monkeypatch.setattr(swot_service, "get_client", lambda: client)
    result = swot_service.generate_swot_v2(SimpleNamespace(project_name="Example", budget="Not known yet"), _valid_market_payload())
    assert len(client.models.calls) == 1
    assert len(result["strengths"]) == 5 and len(result["threats"]) == 3
    assert "status" not in result
    assert client.models.calls[0]["config"].response_json_schema == swot_service.SWOT_V2_SCHEMA
    assert client.models.calls[0]["config"].temperature == 0
    assert "Not known yet" not in client.models.calls[0]["contents"]


def test_swot_v2_retries_once_when_a_quadrant_is_short(monkeypatch):
    from backend.services import swot as swot_service

    short = {name: _swot_points(4) for name in ("strengths", "weaknesses", "opportunities", "threats")}
    short["weaknesses"] = _swot_points(1)
    full = {name: _swot_points(3, "Retry") for name in ("strengths", "weaknesses", "opportunities", "threats")}
    client = _fake_client(short, full)
    monkeypatch.setattr(swot_service, "get_client", lambda: client)
    result = swot_service.generate_swot_v2(SimpleNamespace(project_name="Example"), _valid_market_payload())
    assert len(client.models.calls) == 2
    assert result["weaknesses"][0]["text"] == "Retry 0" and len(result["strengths"]) == 4
    assert "status" not in result


def test_swot_v2_reports_partial_after_failed_retry_and_raises_when_empty(monkeypatch):
    from backend.services import swot as swot_service

    short = {name: _swot_points(3) for name in ("strengths", "weaknesses", "opportunities", "threats")}
    short["threats"] = _swot_points(2)
    client = _fake_client(short)
    monkeypatch.setattr(swot_service, "get_client", lambda: client)
    result = swot_service.generate_swot_v2(SimpleNamespace(project_name="Example"), _valid_market_payload())
    assert len(client.models.calls) == 2
    assert result["status"] == "partial" and "threats" in result["limitation"]

    monkeypatch.setattr(swot_service, "get_client", lambda: _fake_client({}))
    with pytest.raises(swot_service.SWOTGenerationError):
        swot_service.generate_swot_v2(SimpleNamespace(project_name="Example"), _valid_market_payload())


def test_swot_v2_context_preserves_market_sources_for_references():
    from backend.services.swot import _market_context

    market = _valid_market_payload()
    market.update({"schema_version": "2.0", "quality_metadata": {
        **market["quality_metadata"], "overall_confidence_level": "medium"
    }, "domain_signals": {"technical_complexity": {"level": "medium"}}})
    context = _market_context(market)
    assert context["quality_metadata"]["sources"][0]["source_id"] == "S1"
    assert context["domain_signals"]["technical_complexity"]["level"] == "medium"
