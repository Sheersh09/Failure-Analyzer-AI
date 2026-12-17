import html
import json
from datetime import datetime
from urllib.error import HTTPError, URLError

import streamlit as st

from frontend.utils import _badge, call_api, navigate_to, page_header, score_card, show_analysis, va_loader


ML_LEVEL_COLORS = {
    "low": "#15803D",
    "moderate": "#D97706",
    "high": "#DC2626",
    "critical": "#991B1B",
}


def _date(value):
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).strftime("%d %b %Y")
    except (ValueError, AttributeError):
        return "—"


def _resource_status(path, label):
    try:
        call_api(path, "GET", timeout=15)
        return f"{label}: Available"
    except HTTPError as error:
        if error.code == 404:
            return f"{label}: Not generated"
        return f"{label}: Unavailable"
    except (URLError, TimeoutError, json.JSONDecodeError):
        return f"{label}: Unavailable"


def page_projects():
    page_header("My Projects", "A focused view of the ventures you have submitted and the intelligence available for each one.")
    try:
        with va_loader("Loading saved projects..."):
            projects = call_api("/projects") or []
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError):
        st.error("We could not load your projects. Check the API connection in System Status and try again.")
        return

    total = len(projects)
    industries = len({p.get("industry") for p in projects if p.get("industry")})
    current = st.session_state.get("current_project_id")
    a, b, c = st.columns(3)
    for col, label, value in ((a, "Submitted projects", total), (b, "Industries represented", industries), (c, "Active workspace", f"#{current}" if current else "None")):
        with col:
            st.markdown(f"<div class='va-stat'><div class='va-stat-label'>{label}</div><div class='va-stat-value'>{value}</div></div>", unsafe_allow_html=True)

    st.write("")
    if not projects:
        st.markdown("<div class='va-empty'><h3>Your workspace is ready</h3><p class='va-muted'>Submit your first project to start building a market and risk intelligence profile.</p></div>", unsafe_allow_html=True)
        if st.button("Submit a project", type="primary"):
            navigate_to("Submit Project")
        return

    st.markdown("<p class='va-section-label'>Portfolio</p><p class='va-table-note'>Select a project to inspect its latest market analysis.</p>", unsafe_allow_html=True)
    search_query = st.text_input(
        "Filter portfolio",
        placeholder="Search by project name, type, or industry...",
        key="projects_search_filter",
    ).strip().lower()
    rows = [{"ID": p.get("id"), "Project": p.get("project_name") or "Untitled", "Type": p.get("project_type") or "—", "Industry": p.get("industry") or "—", "Submitted": _date(p.get("created_at", ""))} for p in projects]
    filtered_rows = [
        row for row in rows
        if not search_query
        or search_query in str(row["Project"]).lower()
        or search_query in str(row["Type"]).lower()
        or search_query in str(row["Industry"]).lower()
        or search_query in str(row["ID"])
    ]
    if not filtered_rows:
        st.info("No projects match your filter. Clear the search box to show all projects.")
        filtered_rows = rows
    try:
        event = st.dataframe(filtered_rows, use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row", key="projects_table")
    except TypeError:
        st.dataframe(filtered_rows, use_container_width=True, hide_index=True)
        event = None
    picked = list(getattr(getattr(event, "selection", None), "rows", []) or [])
    if picked and picked[0] < len(filtered_rows):
        st.session_state["projects_selected_id"] = int(filtered_rows[picked[0]]["ID"])

    default_id = int(st.session_state.get("projects_selected_id") or current or projects[0].get("id"))
    selected_id = st.number_input("Project ID", min_value=1, step=1, value=default_id, key="projects_id_input")
    selected_project = next((item for item in projects if item.get("id") == int(selected_id)), {})
    if selected_project:
        st.markdown(
            f"<div class='va-callout' style='margin:6px 0 12px'>"
            f"<strong>Selected:</strong> #{int(selected_id)} · {html.escape(str(selected_project.get('project_name') or 'Untitled'))} "
            f"<span style='color:#667085'>({html.escape(str(selected_project.get('project_type') or 'Project'))} · {html.escape(str(selected_project.get('industry') or 'Unspecified industry'))})</span>"
            f"</div>",
            unsafe_allow_html=True,
        )
    if st.button("Load ML risk estimate", use_container_width=True):
        try:
            with va_loader("Loading ML risk estimate..."):
                st.session_state["ml_risk"] = call_api(
                    f"/projects/{int(selected_id)}/ml-risk",
                    "GET",
                    timeout=15,
                )
            st.session_state["ml_risk_project_id"] = int(selected_id)
        except HTTPError as error:
            if error.code == 404:
                st.warning("This project could not be found.")
            elif error.code == 503:
                st.warning("The ML risk model is currently unavailable.")
            else:
                st.error(f"ML risk estimate failed (backend error {error.code}).")
        except (URLError, TimeoutError, json.JSONDecodeError):
            st.error("Could not reach the ML risk service.")
    if st.session_state.get("ml_risk_project_id") == int(selected_id):
        ml_risk = st.session_state.get("ml_risk") or {}
        with st.container(border=True):
            st.subheader("ML Risk Estimate")
            st.caption("Separate machine-learning estimate; it is not the Assessment V2 risk score.")
            ml_cols = st.columns(3)
            with ml_cols[0]:
                score_card("Risk Score", str(ml_risk.get("risk_score", "N/A")), "0–100", "#5146D8")
                if isinstance(ml_risk.get("risk_score"), (int, float)):
                    st.progress(max(0.0, min(1.0, ml_risk["risk_score"] / 100)))
            with ml_cols[1]:
                level = str(ml_risk.get("risk_level") or "unknown")
                score_card("Risk Level", level.title(), "ML estimate", ML_LEVEL_COLORS.get(level, "#6B7280"))
            with ml_cols[2]:
                score_card("Model", str(ml_risk.get("model") or "Unknown"), "Model name", "#475467")

    if st.button("Refresh workspace status", use_container_width=True):
        st.session_state["workspace_status_project_id"] = int(selected_id)
        with va_loader("Checking workspace status..."):
            st.session_state["workspace_status"] = [
                _resource_status(f"/v2/projects/{int(selected_id)}/assessment", "Assessment V2"),
                _resource_status(f"/milestone3/projects/{int(selected_id)}/recommendations-mitigations", "Recommendations"),
                _resource_status(f"/projects/{int(selected_id)}/roadmap", "Roadmap"),
            ]
    if st.session_state.get("workspace_status_project_id") == int(selected_id) and st.session_state.get("workspace_status"):
        badges_html = " ".join(
            _badge(
                item,
                "#15803D" if "Available" in item else ("#D97706" if "Not generated" in item else "#DC2626"),
            )
            for item in st.session_state["workspace_status"]
        )
        st.caption(" · ".join(st.session_state["workspace_status"]))
        st.markdown(badges_html, unsafe_allow_html=True)

    nav_cols = st.columns(3)
    for col, page, label in zip(
        nav_cols,
        ("Risk Assessment", "Recommendations", "System Status"),
        ("Open Assessment", "Open Recommendations", "Check API Status"),
    ):
        if col.button(label, use_container_width=True):
            st.session_state["current_project_id"] = int(selected_id)
            if selected_project.get("project_name"):
                st.session_state["current_project_name"] = selected_project["project_name"]
            navigate_to(page)

    view_col, retry_col = st.columns([1, 1])
    with view_col:
        view_analysis = st.button("View latest analysis", type="primary", use_container_width=True)
    with retry_col:
        retry_analysis = st.button("Regenerate analysis", use_container_width=True)

    if not (view_analysis or retry_analysis):
        return
    selected_project = next((item for item in projects if item.get("id") == int(selected_id)), {})
    try:
        with va_loader("Regenerating market analysis..." if retry_analysis else "Loading latest market analysis..."):
            result = call_api(f"/projects/{int(selected_id)}/market-analysis", "POST" if retry_analysis else "GET", timeout=120 if retry_analysis else 15)
        if result.get("analysis"):
            show_analysis(result["analysis"], project_name=selected_project.get("project_name"), analysis_status=result.get("status", "complete"))
        else:
            st.info("No completed analysis is available for this project yet.")
    except HTTPError as error:
        if error.code == 404:
            st.warning("No saved analysis exists for this project yet. Generate one to continue.")
        elif error.code in (502, 504):
            st.error("The analysis service is temporarily unavailable. The project is saved; try again later.")
        else:
            st.error(f"Could not load the analysis (backend error {error.code}).")
    except TimeoutError:
        st.error("The request timed out. The project is saved; try again later.")
    except (URLError, json.JSONDecodeError, KeyError):
        st.error("Could not reach the analysis service. Check System Status and try again.")
