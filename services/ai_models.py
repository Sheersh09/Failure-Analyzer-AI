"""Temporary V2 validation until backend-owned shared output models exist."""

from datetime import datetime
from typing import Literal

from pydantic import AnyUrl, BaseModel, Field, field_validator, model_validator


EvidenceStatus = Literal["source_verified", "user_provided", "estimate", "assumption", "insufficient_information"]
Confidence = Literal["low", "medium", "high"] | None


class SourceReference(BaseModel):
    source_id: str
    title: str
    publisher: str | None = None
    url: AnyUrl
    published_at: str | None = None
    accessed_at: datetime
    supporting_excerpt: str | None = None


class MarketEstimate(BaseModel):
    value: float | None = Field(default=None, ge=0)
    value_low: float | None = Field(default=None, ge=0)
    value_high: float | None = Field(default=None, ge=0)
    currency: str | None = None
    value_usd: float | None = None
    geography: str | None = None
    period: str | None = None
    methodology: str | None = None
    evidence_status: Literal["source_verified", "estimate", "insufficient_information"] = "insufficient_information"
    source_ids: list[str] = Field(default_factory=list)
    confidence_level: Confidence = None
    limitations: list[str] = Field(default_factory=list)

    @field_validator("currency")
    @classmethod
    def valid_currency_code(cls, value):
        if value is not None and (len(value) != 3 or not value.isascii() or not value.isalpha() or value.upper() != value):
            raise ValueError("currency must be an uppercase three-letter code")
        return value


class GrowthObservation(BaseModel):
    year: int
    classification: Literal["historical_actual", "historical_estimate", "current_partial", "forecast"]
    market_size: float | None = None
    currency: str | None = None
    market_size_usd: float | None = None
    growth_rate_pct: float | None = None
    source_ids: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class EvidenceFinding(BaseModel):
    title: str
    description: str
    evidence_status: EvidenceStatus
    source_ids: list[str] = Field(default_factory=list)
    confidence_level: Confidence = None
    limitations: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def supported_findings_need_sources(self):
        if self.evidence_status == "source_verified" and not self.source_ids:
            raise ValueError("source_verified findings require source references")
        return self


class MarketSizeV2(BaseModel):
    tam: MarketEstimate | None = None
    sam: MarketEstimate | None = None
    som: MarketEstimate | None = None
    cagr_pct: float | None = None
    cagr_period: str | None = None
    cagr_source_ids: list[str] = Field(default_factory=list)
    cagr_evidence_status: Literal["source_verified", "estimate", "insufficient_information"] = "insufficient_information"

    @model_validator(mode="before")
    @classmethod
    def preserve_legacy_cagr_status(cls, value):
        if isinstance(value, dict) and value.get("cagr_pct") is not None and "cagr_evidence_status" not in value:
            value = {**value, "cagr_evidence_status": "source_verified" if value.get("cagr_source_ids") else "insufficient_information"}
        return value


class GrowthTrendsV2(BaseModel):
    trend_direction: Literal["declining", "stagnant", "moderate_growth", "high_growth", "unknown"] = "unknown"
    yearly_series: list[GrowthObservation] = Field(default_factory=list)
    summary: str = ""
    evidence_status: Literal["source_verified", "estimate", "insufficient_information"] = "insufficient_information"

    @model_validator(mode="before")
    @classmethod
    def preserve_legacy_trend_status(cls, value):
        if isinstance(value, dict) and value.get("trend_direction", "unknown") != "unknown" and "evidence_status" not in value:
            value = {**value, "evidence_status": "source_verified" if any(item.get("source_ids") for item in value.get("yearly_series", [])) else "insufficient_information"}
        return value

    @model_validator(mode="after")
    def classified_trend_needs_references(self):
        if self.trend_direction != "unknown" and self.evidence_status == "insufficient_information":
            raise ValueError("Classified growth trends require evidence status")
        if self.evidence_status == "source_verified" and not any(item.source_ids for item in self.yearly_series):
            raise ValueError("source_verified growth trends require source references")
        return self


class MarketAnalysisBlock(BaseModel):
    summary: str = ""
    target_market_description: str = ""
    market_size: MarketSizeV2 = Field(default_factory=MarketSizeV2)
    growth_trends: GrowthTrendsV2 = Field(default_factory=GrowthTrendsV2)
    opportunities: list[EvidenceFinding] = Field(default_factory=list)
    challenges: list[EvidenceFinding] = Field(default_factory=list)
    data_date_range: dict[str, int | None] = Field(default_factory=lambda: {"start_year": None, "end_year": None})


class Competitor(BaseModel):
    name: str
    competitor_type: Literal["DIRECT", "INDIRECT"]
    product_or_service: str | None = None
    positioning: str | None = None
    key_advantage: str | None = None
    key_gap: str | None = None
    market_share_pct: float | None = None
    estimated_revenue: float | None = None
    revenue_currency: str | None = None
    growth_rate_pct: float | None = None
    market_position_description: str | None = None
    source_ids: list[str] = Field(default_factory=list)
    verification_status: Literal["verified", "partially_verified", "unverified"] = "unverified"


class CompetitorComparison(BaseModel):
    dimension: str
    description: str
    source_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def comparison_needs_sources(self):
        if not self.source_ids:
            raise ValueError("Competitor comparisons require source references")
        return self


class DifferentiationAssessment(BaseModel):
    level: Literal["weak", "moderate", "strong", "unknown"] = "unknown"
    rationale: str = ""
    source_ids: list[str] = Field(default_factory=list)
    evidence_status: Literal["source_verified", "estimate", "insufficient_information"] = "insufficient_information"

    @model_validator(mode="after")
    def supported_differentiation_needs_sources(self):
        if self.level != "unknown" and self.evidence_status == "insufficient_information":
            raise ValueError("Unsupported differentiation must remain unknown")
        if self.level != "unknown" and not self.rationale.strip():
            raise ValueError("Classified differentiation requires a rationale")
        return self


class CompetitorAnalysisV2(BaseModel):
    status: Literal["found", "partial", "insufficient", "unavailable"] = "unavailable"
    status_reason: str = ""
    saturation_level: Literal["low", "moderate", "high", "oversaturated", "unknown"] = "unknown"
    saturation_evidence_status: Literal["source_verified", "estimate", "insufficient_information"] = "insufficient_information"
    competitors: list[Competitor] = Field(default_factory=list)
    comparisons: list[CompetitorComparison] = Field(default_factory=list)
    differentiation_assessment: DifferentiationAssessment = Field(default_factory=DifferentiationAssessment)
    user_provided_competitors: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def preserve_legacy_saturation_status(cls, value):
        if isinstance(value, dict) and value.get("saturation_level", "unknown") != "unknown" and "saturation_evidence_status" not in value:
            sourced = any(item.get("verification_status") in {"verified", "partially_verified"} and item.get("source_ids") for item in value.get("competitors", []))
            value = {**value, "saturation_evidence_status": "source_verified" if sourced else "insufficient_information"}
        return value

    @model_validator(mode="after")
    def saturation_needs_competitor_evidence(self):
        if self.saturation_level != "unknown" and self.saturation_evidence_status == "insufficient_information":
            raise ValueError("Saturation classifications require evidence status")
        if self.saturation_evidence_status == "source_verified" and not any(
            item.verification_status in {"verified", "partially_verified"} and item.source_ids
            for item in self.competitors
        ):
            raise ValueError("Saturation classifications require sourced competitor evidence")
        return self


class DomainSignal(BaseModel):
    level: Literal["low", "medium", "high", "unknown"] = "unknown"
    rationale: str = ""
    evidence_status: EvidenceStatus = "insufficient_information"
    source_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def supported_signal_needs_rationale_and_sources(self):
        if self.level != "unknown":
            if self.evidence_status == "insufficient_information":
                raise ValueError("Unsupported domain signals must remain unknown")
            if not self.rationale.strip():
                raise ValueError("Classified domain signals require a rationale")
        if self.evidence_status == "source_verified" and not self.source_ids:
            raise ValueError("source_verified domain signals require source references")
        return self


class DomainSignals(BaseModel):
    technical_complexity: DomainSignal = Field(default_factory=DomainSignal)
    regulatory_exposure: DomainSignal = Field(default_factory=DomainSignal)
    operational_complexity: DomainSignal = Field(default_factory=DomainSignal)
    problem_clarity: DomainSignal = Field(default_factory=DomainSignal)


class QualityMetadata(BaseModel):
    overall_confidence_level: Literal["low", "medium", "high", "unknown"] = "unknown"
    evidence_coverage: Literal["low", "medium", "high", "unknown"] = "unknown"
    missing_information: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    research_limitations: list[str] = Field(default_factory=list)
    sources: list[SourceReference] = Field(default_factory=list)


class MarketAnalysisV2(BaseModel):
    schema_version: Literal["2.0"] = "2.0"
    project_id: int
    generated_at: datetime
    model: str
    research_status: Literal["complete", "partial", "unavailable", "ungrounded"]
    market_analysis: MarketAnalysisBlock
    competitor_analysis: CompetitorAnalysisV2
    domain_signals: DomainSignals
    quality_metadata: QualityMetadata

    @model_validator(mode="after")
    def source_references_exist(self):
        sources = {item.source_id for item in self.quality_metadata.sources}
        def check(value):
            if isinstance(value, BaseModel):
                if isinstance(value, MarketEstimate) and value.value is not None:
                    if not value.currency or not value.methodology or value.evidence_status == "insufficient_information":
                        raise ValueError("Market estimates require currency, methodology, and evidence status")
                    if value.evidence_status == "source_verified" and not value.source_ids:
                        raise ValueError("source_verified market estimates require source references")
                if isinstance(value, MarketEstimate) and value.value is not None:
                    if value.value_low is not None and value.value_low > value.value or value.value_high is not None and value.value > value.value_high:
                        raise ValueError("Market estimate bounds must contain value")
                if isinstance(value, MarketSizeV2) and value.cagr_pct is not None:
                    if not value.cagr_period or value.cagr_evidence_status == "insufficient_information":
                        raise ValueError("CAGR requires a period and evidence status")
                    if value.cagr_evidence_status == "source_verified" and not value.cagr_source_ids:
                        raise ValueError("source_verified CAGR requires source references")
                if isinstance(value, DifferentiationAssessment) and value.level != "unknown" and value.evidence_status == "source_verified" and not value.source_ids:
                    raise ValueError("Differentiation classifications require source references")
                if isinstance(value, GrowthObservation) and any(
                    item is not None for item in (value.market_size, value.growth_rate_pct)
                ) and not value.source_ids:
                    raise ValueError("Numeric growth observations require source references")
                if isinstance(value, Competitor) and value.verification_status in {"verified", "partially_verified"} and not value.source_ids:
                    raise ValueError("Researched competitors require source references")
                for name in ("source_ids", "cagr_source_ids"):
                    refs = getattr(value, name, [])
                    if any(ref not in sources for ref in refs):
                        raise ValueError("Unknown source reference")
                if getattr(value, "evidence_status", None) == "source_verified" and hasattr(value, "source_ids") and not value.source_ids:
                    raise ValueError("source_verified evidence requires source references")
                if getattr(value, "verification_status", None) == "verified" and not value.source_ids:
                    raise ValueError("verified competitor requires source references")
                for field in type(value).model_fields:
                    check(getattr(value, field))
            elif isinstance(value, list):
                for item in value:
                    check(item)
        check(self.market_analysis)
        check(self.competitor_analysis)
        check(self.domain_signals)
        return self


class RiskCategory(BaseModel):
    score: int | None = Field(default=None, ge=0, le=100)
    status: Literal["assessed", "insufficient_information", "partially_assessed"]
    risk_level: Literal["low", "moderate", "high", "critical", "unknown"]
    explanation: str
    basis: Literal["sourced", "estimated", "user_provided", "unknown"] = "unknown"
    key_factors: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)


class RiskAssessmentV2(BaseModel):
    overall_risk_score: int | None = Field(default=None, ge=0, le=100)
    risk_level: Literal["low", "moderate", "high", "critical", "unknown"] = "unknown"
    categories: dict[Literal["financial", "market", "technical", "operational", "execution"], RiskCategory]
    key_risk_factors: list[str] = Field(default_factory=list)
    scoring_coverage_pct: float | None = None


class FeasibilityMetric(BaseModel):
    score: int | None = Field(default=None, ge=0, le=100)
    status: Literal["assessed", "insufficient_information", "partially_assessed"]
    explanation: str
    evidence_refs: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)


class FeasibilityV2(BaseModel):
    feasibility_score: int | None = Field(default=None, ge=0, le=100)
    feasibility_level: Literal["high_feasibility", "feasible_with_minor_adjustments", "moderate_feasibility", "low_feasibility", "unknown"] = "unknown"
    assessment_metrics: dict[Literal["financial_sustainability", "team_capability", "competitive_advantage", "resource_availability"], FeasibilityMetric]
    scoring_coverage_pct: float | None = None
    aggregation_note: str | None = None


class SuccessPrediction(BaseModel):
    success_probability: int | None = Field(default=None, ge=5, le=95)
    label: Literal["low", "moderate", "high", "unknown"] = "unknown"
    interpretation: Literal["heuristic_not_calibrated_probability"] = "heuristic_not_calibrated_probability"
    calibrated: Literal[False] = False
    explanation: str
    coverage_status: Literal["complete", "partial", "insufficient_information"]


class AssessmentMetadata(BaseModel):
    scoring_version: str = "1.0"
    market_analysis_schema_version: str | None = None
    evidence_coverage: Literal["low", "medium", "high", "unknown"] = "unknown"
    calibrated_probability_available: Literal[False] = False


class AssessmentV2(BaseModel):
    schema_version: Literal["2.0"] = "2.0"
    project_id: int
    generated_at: datetime
    risk_assessment: RiskAssessmentV2
    feasibility: FeasibilityV2
    success_prediction: SuccessPrediction
    swot_analysis: dict
    missing_information: list[str]
    assumptions: list[str]
    limitations: list[str] = Field(default_factory=list)
    assessment_metadata: AssessmentMetadata
