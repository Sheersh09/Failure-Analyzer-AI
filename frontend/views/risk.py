import html
import json
import time
from collections import Counter
from urllib.error import HTTPError, URLError

import streamlit as st

from frontend.utils import (
    call_api,
    call_api_bytes,
    donut_breakdown_chart,
    donut_gauge_chart,
    evidence_badge,
    horizontal_score_bars,
    navigate_to,
    page_header,
    va_loader,
)


LEVEL_COLORS = {
    "low": "#15803D",
    "moderate": "#D97706",
    "high": "#DC2626",
    "critical": "#991B1B",
    "unknown": "#6B7280",
}
STATUS_COLORS = {
    "assessed": "#15803D",
    "partially_assessed": "#D97706",
    "insufficient_information": "#6B7280",
    "complete": "#15803D",
    "partial": "#D97706",
    "unavailable": "#DC2626",
    "unknown": "#6B7280",
    "high_feasibility": "#15803D",
    "feasible_with_minor_adjustments": "#0EA5E9",
    "moderate_feasibility": "#D97706",
    "low_feasibility": "#DC2626",
}
SWOT_BOXES = [
    ("strengths", "Strengths", "#ECFDF3", "#166534"),
    ("weaknesses", "Weaknesses", "#FEF2F2", "#991B1B"),
    ("opportunities", "Opportunities", "#EEF2FF", "#3730A3"),
    ("threats", "Threats", "#FFFBEB", "#92400E"),
]


def _detail(error: HTTPError) -> str:
    try:
        detail = json.loads(error.read().decode("utf-8")).get("detail", "Request failed")
        return detail if isinstance(detail, str) else json.dumps(detail)
    except (ValueError, UnicodeDecodeError, AttributeError):
        return "Request failed"


def _badge(label, color):
    safe_color = html.escape(str(color))
    return (
        f"<span class='va-pill' style='background:{safe_color}16;color:{safe_color};"
        f"border:1px solid {safe_color}40'>"
        f"<span style='width:6px;height:6px;border-radius:999px;background:{safe_color};display:inline-block'></span>"
        f"{html.escape(str(label or 'Unknown').replace('_', ' ').title())}</span>"
    )


def _score(value):
    return "N/A" if value is None else f"{value:.0f}"


def _items(values):
    if not values:
        return "<li>No data returned</li>"
    rendered = []
    for item in values:
        if isinstance(item, dict):
            text = item.get("text") or item.get("title") or item.get("description") or "Unlabeled point"
            evidence = item.get("evidence_status")
            refs = item.get("evidence_refs") or []
            suffix = []
            if evidence:
                suffix.append(str(evidence).replace("_", " "))
            if refs:
                suffix.append("sources: " + ", ".join(str(ref) for ref in refs))
            detail = f" <small>({' · '.join(suffix)})</small>" if suffix else ""
            rendered.append(f"<li>{html.escape(str(text))}{detail}</li>")
        else:
            rendered.append(f"<li>{html.escape(str(item))}</li>")
    return "".join(rendered)


def _swot_card(title, values, bg, fg):
    count = len(values) if isinstance(values, list) else 0
    st.markdown(
        f"<div class='va-swot' style='background:{bg};color:{fg};border-top:3px solid {fg}'>"
        f"<div class='va-swot-header'>"
        f"<div class='va-swot-title'>{html.escape(title)}</div>"
        f"<span class='va-swot-count' style='color:{fg}'>{count} item{'s' if count != 1 else ''}</span>"
        f"</div>"
        f"<ul>{_items(values)}</ul></div>",
        unsafe_allow_html=True,
    )


def show_assessment(response: dict):
    result = response.get("result", response) if isinstance(response, dict) else {}
    result = result if isinstance(result, dict) else {}
    risk = result.get("risk_assessment") or {}
    feasibility = result.get("feasibility") or {}
    prediction = result.get("success_prediction") or {}
    swot = result.get("swot_analysis") or {}
    categories = risk.get("categories") or {}
    metrics = feasibility.get("assessment_metrics") or {}

    risk_level = risk.get("risk_level") or "unknown"
    risk_color = LEVEL_COLORS.get(risk_level, LEVEL_COLORS["unknown"])
    feasibility_level = feasibility.get("feasibility_level") or "unknown"
    feasibility_color = STATUS_COLORS.get(feasibility_level, "#5146D8")
    probability = prediction.get("success_probability")

    st.markdown("<p class='va-section-label'>Assessment V2 · Decision overview</p>", unsafe_allow_html=True)

    tab_overview, tab_risk, tab_feasibility, tab_swot = st.tabs([
        "Overview",
        "Risk Breakdown",
        "Feasibility",
        "SWOT Matrix",
    ])

    with tab_overview:
        cols = st.columns(3)
        with cols[0]:
            with st.container(border=True):
                donut_gauge_chart(
                    "Overall Risk Score",
                    risk.get("overall_risk_score"),
                    risk_color,
                    risk_level.replace("_", " ").upper(),
                )
        with cols[1]:
            with st.container(border=True):
                donut_gauge_chart(
                    "Feasibility Score",
                    feasibility.get("feasibility_score"),
                    feasibility_color,
                    feasibility_level.replace("_", " ").title(),
                )
        with cols[2]:
            with st.container(border=True):
                donut_gauge_chart(
                    "Success Index (Heuristic)",
                    probability,
                    "#4F46E5",
                    f"{prediction.get('label', 'unknown').title()} · Heuristic",
                )

        if risk.get("overall_risk_score") is None:
            missing_cats = []
            for name, item in categories.items():
                for m in (item or {}).get("missing_information") or []:
                    missing_cats.append(f"{name.title()}: {m}")
            coverage_pct = risk.get("scoring_coverage_pct")
            reason_parts = []
            if coverage_pct is not None:
                reason_parts.append(f"risk coverage is {coverage_pct}%")
            if missing_cats:
                reason_parts.append("; ".join(missing_cats[:4]))
            if reason_parts:
                st.warning("Overall risk score unavailable — " + " · ".join(reason_parts))

        if risk.get("scoring_coverage_pct") is not None or feasibility.get("scoring_coverage_pct") is not None:
            st.caption(
                f"Coverage · Risk: {risk.get('scoring_coverage_pct', 'N/A')}% · "
                f"Feasibility: {feasibility.get('scoring_coverage_pct', 'N/A')}%"
            )

        if categories:
            level_counts = Counter((item or {}).get("risk_level", "unknown").title() for item in categories.values())
            basis_counts = Counter((item or {}).get("basis", "unknown").replace("_", " ").title() for item in categories.values())
            d_left, d_right = st.columns(2)
            with d_left:
                with st.container(border=True):
                    donut_breakdown_chart(
                        "Risk Level Distribution (5 Categories)",
                        list(level_counts.items()),
                        color_map={
                            "Low": "#15803D",
                            "Moderate": "#D97706",
                            "High": "#DC2626",
                            "Critical": "#991B1B",
                            "Unknown": "#6B7280",
                        },
                        height=225,
                    )
            with d_right:
                with st.container(border=True):
                    donut_breakdown_chart(
                        "Evidence Basis Mix",
                        list(basis_counts.items()),
                        color_map={
                            "Sourced": "#15803D",
                            "User Provided": "#0284C7",
                            "Estimated": "#D97706",
                            "Unknown": "#6B7280",
                        },
                        height=225,
                    )

        if prediction.get("explanation"):
            with st.container(border=True):
                st.subheader("Success Index (Heuristic)")
                st.write(prediction["explanation"])
                st.caption(f"Coverage: {prediction.get('coverage_status', 'unknown')} · Heuristic indicator, not a calibrated probability")

        missing = result.get("missing_information") or []
        assumptions = result.get("assumptions") or []
        left, right = st.columns(2)
        with left:
            with st.container(border=True):
                st.subheader("Information Needed")
                for item in missing or ["None identified"]:
                    st.markdown(f"- {item}")
        with right:
            with st.container(border=True):
                st.subheader("Assumptions")
                for item in assumptions or ["None identified"]:
                    st.markdown(f"- {item}")

    with tab_risk:
        if not categories:
            st.info("No risk categories were returned.")
        else:
            with st.container(border=True):
                horizontal_score_bars(
                    "Risk Scores by Category (0–100, lower is better)",
                    [
                        (
                            cat.replace("_", " ").title(),
                            (item or {}).get("score"),
                            LEVEL_COLORS.get((item or {}).get("risk_level", "unknown"), LEVEL_COLORS["unknown"]),
                            f"{(item or {}).get('risk_level', 'unknown').title()} ({(item or {}).get('status', 'unknown')})",
                        )
                        for cat, item in categories.items()
                    ],
                    max_value=100,
                    height=220,
                )
            for category, item in categories.items():
                item = item or {}
                color = LEVEL_COLORS.get(item.get("risk_level", "unknown"), LEVEL_COLORS["unknown"])
                with st.container(border=True):
                    top = st.columns([1.2, 0.75, 0.8])
                    with top[0]:
                        st.markdown(f"**{html.escape(category.replace('_', ' ').title())}**")
                    with top[1]:
                        status_html = _badge(item.get("status"), STATUS_COLORS.get(item.get("status"), "#6B7280"))
                        basis_html = f" {evidence_badge(item['basis'])}" if item.get("basis") else ""
                        st.markdown(f"{status_html}{basis_html}", unsafe_allow_html=True)
                    with top[2]:
                        st.markdown(
                            f"<strong style='color:{color}'>{_score(item.get('score'))} · "
                            f"{html.escape(str(item.get('risk_level', 'unknown')).title())}</strong>",
                            unsafe_allow_html=True,
                        )
                    if item.get("explanation"):
                        st.write(item["explanation"])
                    if isinstance(item.get("score"), (int, float)):
                        st.progress(max(0.0, min(1.0, float(item["score"]) / 100)))
                    if item.get("key_factors"):
                        st.markdown("**Key factors**")
                        for factor in item["key_factors"]:
                            st.markdown(f"- {factor}")
                    if item.get("missing_information"):
                        st.caption("Missing: " + ", ".join(item["missing_information"]))

        if risk.get("key_risk_factors"):
            with st.container(border=True):
                st.subheader("Key Risk Factors")
                for factor in risk["key_risk_factors"]:
                    st.markdown(f"- {factor}")

    with tab_feasibility:
        if metrics:
            with st.container(border=True):
                horizontal_score_bars(
                    "Feasibility Metrics (0–100, higher is better)",
                    [
                        (
                            metric.replace("_", " ").title(),
                            (item or {}).get("score"),
                            "#10B981" if ((item or {}).get("score") or 0) >= 65 else ("#D97706" if ((item or {}).get("score") or 0) >= 40 else "#DC2626"),
                            str((item or {}).get("status", "unknown")).replace("_", " ").title(),
                        )
                        for metric, item in metrics.items()
                    ],
                    max_value=100,
                    height=205,
                )
        for metric, item in metrics.items():
            item = item or {}
            with st.container(border=True):
                st.markdown(f"**{html.escape(metric.replace('_', ' ').title())}**")
                metric_cols = st.columns([0.25, 0.75])
                with metric_cols[0]:
                    st.markdown(f"<div class='va-score-value' style='font-size:1.75rem'>{_score(item.get('score'))}</div>", unsafe_allow_html=True)
                with metric_cols[1]:
                    st.markdown(_badge(item.get("status"), STATUS_COLORS.get(item.get("status"), "#6B7280")), unsafe_allow_html=True)
                    if isinstance(item.get("score"), (int, float)):
                        st.progress(max(0.0, min(1.0, float(item["score"]) / 100)))
                    if item.get("explanation"):
                        st.write(item["explanation"])
                    if item.get("missing_information"):
                        st.caption("Missing: " + ", ".join(item["missing_information"]))
        if feasibility.get("aggregation_note"):
            st.caption(feasibility["aggregation_note"])

    with tab_swot:
        swot_status = swot.get("status")
        if swot_status in {"partial", "unavailable"}:
            limit_text = swot.get("limitation") or "Some SWOT points could not be generated from the current evidence."
            st.warning(f"SWOT status: {swot_status.title()} — {limit_text}")
        swot_cols = st.columns(2)
        for index, (key, label, bg, fg) in enumerate(SWOT_BOXES):
            with swot_cols[index % 2]:
                _swot_card(label, swot.get(key), bg, fg)
            if index == 1:
                swot_cols = st.columns(2)

    metadata = result.get("assessment_metadata") or {}
    st.caption(
        f"Scoring version: {metadata.get('scoring_version', 'unknown')} · "
        f"Evidence coverage: {metadata.get('evidence_coverage', 'unknown')}"
    )


def page_risk():
    page_header(
        "Risk, SWOT & Feasibility",
        "Generate or load the latest Assessment V2 for a project, with partial evidence shown explicitly.",
    )

    default_id = st.session_state.get("current_project_id") or 1
    project_id = st.number_input("Project ID", min_value=1, step=1, value=int(default_id), key="risk_project_id")
    if st.session_state.get("current_project_name"):
        st.caption(f"Active project: {st.session_state['current_project_name']}")

    generate_col, load_col = st.columns(2)
    generate = generate_col.button("Generate Assessment V2", type="primary", use_container_width=True)
    load_latest = load_col.button("Load latest V2", use_container_width=True)

    response = None
    if generate or load_latest:
        method = "POST" if generate else "GET"
        try:
            started = time.perf_counter()
            with va_loader("Generating Assessment V2 — this may take a few minutes..." if generate else "Loading Assessment V2..."):
                response = call_api(f"/v2/projects/{int(project_id)}/assessment", method, timeout=120 if generate else 15)
            elapsed = time.perf_counter() - started
            st.session_state["risk_last_response"] = response
            st.session_state["risk_last_project_id"] = int(project_id)
            st.session_state["risk_last_elapsed"] = elapsed if generate else None
        except HTTPError as error:
            if error.code == 404:
                st.warning("No V2 assessment is saved for this project yet. Generate one first.")
            elif error.code == 409:
                st.warning(f"This project is not ready for Assessment V2: {_detail(error)}")
            elif error.code in (502, 504):
                st.error(f"Assessment V2 could not be generated: {_detail(error)}")
            else:
                st.error(f"Backend error {error.code}: {_detail(error)}")
            return
        except TimeoutError:
            st.error("The request timed out. The project remains saved; try loading the latest assessment later.")
            return
        except URLError:
            st.error("Could not reach the backend.")
            return
        except json.JSONDecodeError:
            st.error("The backend returned an invalid JSON response.")
            return
    elif st.session_state.get("risk_last_project_id") == int(project_id):
        response = st.session_state.get("risk_last_response")

    if not response:
        return

    elapsed = st.session_state.get("risk_last_elapsed")
    if elapsed is not None:
        label = "within" if elapsed <= 5 else "above"
        st.caption(f"Assessment report generation time: {elapsed:.2f}s ({label} the 5s target; measured client-side, not a guarantee).")
    show_assessment(response)

    st.divider()
    action_cols = st.columns(3)
    with action_cols[0]:
        st.download_button(
            "Download Assessment V2 JSON",
            data=json.dumps(response, indent=2, default=str),
            file_name=f"ventureanalyzer-assessment-v2-{int(project_id)}.json",
            mime="application/json",
            use_container_width=True,
        )
    with action_cols[1]:
        try:
            with va_loader("Preparing consolidated PDF report..."):
                report_pdf = call_api_bytes(
                    f"/projects/{int(project_id)}/assessment-report",
                    "GET",
                    timeout=30,
                )
            st.download_button(
                "Download consolidated assessment PDF",
                data=report_pdf,
                file_name=f"ventureanalyzer-assessment-{int(project_id)}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        except HTTPError as error:
            if error.code == 404:
                st.info("Generate Assessment V2 before downloading the consolidated report.")
            else:
                st.warning(f"The consolidated report is unavailable (backend error {error.code}).")
        except (URLError, TimeoutError):
            st.warning("Could not reach the report service. The assessment is still available above.")
    with action_cols[2]:
        if st.button("Open Recommendations & Mitigations", use_container_width=True):
            st.session_state["current_project_id"] = int(project_id)
            navigate_to("Recommendations")
