import html

import streamlit as st

from frontend.utils import call_api, inject_styles, navigate_back, navigate_to
from frontend.views.home import page_home
from frontend.views.projects import page_projects
from frontend.views.risk import page_risk
from frontend.views.status import page_status
from frontend.views.submit import page_submit
from frontend.views.strategy import page_strategy

st.set_page_config(
    page_title="VentureAnalyzer",
    page_icon="VA",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_styles()

if "page" not in st.session_state:
    st.session_state["page"] = "Home"

NAV_ITEMS = (
    "Submit Project",
    "Risk Assessment",
    "My Projects",
    "System Status",
    "Recommendations",
)


def _sidebar_health():
    online = False
    try:
        online = call_api("/health", timeout=3).get("status") == "ok"
    except Exception:
        online = False
    color = "#22C55E" if online else "#F87171"
    dot_class = "va-status-dot va-status-dot-live" if online else "va-status-dot va-status-dot-down"
    label = "API online" if online else "API offline"
    st.markdown(
        f"<div class='va-status'><span class='{dot_class}' style='background:{color}'></span>{label}</div>",
        unsafe_allow_html=True,
    )
    current_id = st.session_state.get("current_project_id")
    current_name = st.session_state.get("current_project_name")
    if current_id:
        name_text = f" · {html.escape(str(current_name))}" if current_name else ""
        st.markdown(
            f"<div class='va-sidebar-chip'><strong>Active Project</strong><br>#{int(current_id)}{name_text}</div>",
            unsafe_allow_html=True,
        )


page = st.session_state["page"]
if page == "Home":
    st.markdown(
        "<style>"
        "section[data-testid='stSidebar'],"
        "[data-testid='stSidebarCollapsedControl'],"
        "[data-testid='collapsedControl'],"
        "header[data-testid='stHeader'] { display: none !important; }"
        ".block-container,"
        "[data-testid='stMainBlockContainer'] {"
        "  max-width: 100% !important;"
        "  width: 100% !important;"
        "  padding: 2rem 3rem 2.5rem !important;"
        "}"
        "</style>",
        unsafe_allow_html=True,
    )
    page_home()
else:
    with st.sidebar:
        st.markdown(
            "<div class='va-brand-lockup'><span class='va-mark'>VA</span><span><div class='va-brand'>VentureAnalyzer</div>"
            "<div class='va-brand-sub'>Startup intelligence workspace</div></span></div>"
            "<div class='va-nav-label'>Workspace</div>",
            unsafe_allow_html=True,
        )
        for name in NAV_ITEMS:
            active = page == name
            if st.button(
                name,
                key=f"nav_{name}",
                type="primary" if active else "secondary",
                use_container_width=True,
            ):
                if not active:
                    navigate_to(name)
        st.divider()
        _sidebar_health()

    if page == "Submit Project":
        page_submit()
    elif page == "Risk Assessment":
        page_risk()
    elif page == "My Projects":
        page_projects()
    elif page == "Recommendations":
        page_strategy()
    else:
        page_status()

    st.write("")
    st.divider()
    history = st.session_state.get("page_history") or []
    prev_label = history[-1] if history else "Home"
    trail = " → ".join((history + [page])[-4:]) if history else f"Home → {page}"
    back_col, trail_col = st.columns([1, 4])
    with back_col:
        if st.button(
            "← Back",
            key="page_back_btn",
            type="secondary",
            use_container_width=True,
            help=f"Go back to {prev_label}",
        ):
            navigate_back()
    with trail_col:
        st.caption(f"Previous: {prev_label} · Path: {trail}")

st.divider()
st.markdown(
    "<p class='va-footer'>Powered by Gemini</p>",
    unsafe_allow_html=True,
)
