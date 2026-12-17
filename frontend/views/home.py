import html

import streamlit as st

from frontend.utils import navigate_to


MODULES = (
    (
        "Stage 01",
        "Project Intake & Market Intelligence",
        "Capture startup fundamentals, runway, and competitors, then generate structured MarketAnalysisV2 insights.",
        "Open Submit Project",
        "Submit Project",
        "#4F46E5",
    ),
    (
        "Stage 02",
        "Risk, SWOT & Feasibility V2",
        "Run deterministic five-category risk scoring, four feasibility metrics, SWOT analysis, and exportable PDF reports.",
        "Open Risk Assessment",
        "Risk Assessment",
        "#7C3AED",
    ),
    (
        "Stage 03",
        "Portfolio & ML Risk View",
        "Browse submitted ventures, inspect saved analyses, check workspace readiness, and run ML risk estimates.",
        "Open My Projects",
        "My Projects",
        "#0EA5E9",
    ),
    (
        "Stage 04",
        "Recommendations & LangGraph Agents",
        "Generate mitigation plans, build phased roadmaps, and ask Finance, Research, or What-If specialist agents.",
        "Open Recommendations",
        "Recommendations",
        "#10B981",
    ),
)


def page_home():
    st.markdown(
        "<div class='va-landing-hero'>"
        "<div class='va-landing-badge'>"
        "<span class='va-status-dot va-status-dot-live' style='background:#22C55E'></span>"
        "Failure Prediction AI · Startup &amp; Project Risk Analyzer"
        "</div>"
        "<h1 class='va-landing-title'>Welcome to <span>VentureAnalyzer</span></h1>"
        "<p class='va-landing-subtitle'>"
        "Evaluate startup ideas, business proposals, and project plans before committing resources. "
        "VentureAnalyzer combines MarketAnalysisV2 intelligence, deterministic Assessment V2 risk and feasibility "
        "scoring, SWOT evaluation, strategic mitigations, and interactive LangGraph agents in one workspace."
        "</p>"
        "<div class='va-landing-metrics'>"
        "<div class='va-landing-metric'><div class='va-landing-metric-num'>5 Risks</div><div class='va-landing-metric-label'>Financial, Market, Tech, Ops, Execution</div></div>"
        "<div class='va-landing-metric'><div class='va-landing-metric-num'>4 Metrics</div><div class='va-landing-metric-label'>Deterministic Feasibility Scoring</div></div>"
        "<div class='va-landing-metric'><div class='va-landing-metric-num'>SWOT V2</div><div class='va-landing-metric-label'>Evidence-linked Strategic Matrix</div></div>"
        "<div class='va-landing-metric'><div class='va-landing-metric-num'>3 Agents</div><div class='va-landing-metric-label'>Finance, Research &amp; What-If</div></div>"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    cta_left, cta_right = st.columns([1.3, 1])
    with cta_left:
        if st.button("Let's Start →", type="primary", use_container_width=True, key="landing_lets_start"):
            navigate_to("My Projects")
    with cta_right:
        if st.button("Submit a New Project", type="secondary", use_container_width=True, key="landing_submit_new"):
            navigate_to("Submit Project")

    st.write("")
    st.markdown(
        "<p class='va-section-label'>Workspace Pipeline</p>"
        "<p class='va-table-note'>Jump straight to any stage of the venture intelligence workflow.</p>",
        unsafe_allow_html=True,
    )

    cols = st.columns(4)
    for idx, (stage, title, desc, btn_label, target_page, accent) in enumerate(MODULES):
        with cols[idx]:
            st.markdown(
                f"<div class='va-feature-card' style='border-top-color:{html.escape(accent)}'>"
                f"<span class='va-feature-step'>{html.escape(stage)}</span>"
                f"<h3 class='va-feature-title'>{html.escape(title)}</h3>"
                f"<p class='va-feature-desc'>{html.escape(desc)}</p>"
                f"</div>",
                unsafe_allow_html=True,
            )
            if st.button(btn_label, key=f"landing_nav_{target_page}", use_container_width=True):
                navigate_to(target_page)
