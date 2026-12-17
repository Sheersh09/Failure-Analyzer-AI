import time

import streamlit as st

from frontend.utils import API_URL, call_api, page_header, va_loader


def page_status():
    page_header(
        "System Status",
        "Check whether the API and database are reachable.",
    )
    st.markdown("<div class='va-callout'>These checks use live responses from the configured FastAPI service. A green state confirms the endpoint responded successfully.</div>", unsafe_allow_html=True)
    st.write("")
    columns = st.columns(2)
    with va_loader("Checking backend and database status..."):
        for column, (label, path) in zip(columns, [("Backend", "/health"), ("Database", "/health/db")]):
            response = {}
            error_message = None
            started = time.perf_counter()
            try:
                response = call_api(path)
                online = response.get("status") == "ok"
            except Exception as error:
                online = False
                error_message = str(error) or "Request failed"
            latency_ms = int((time.perf_counter() - started) * 1000)
            color = "#15803D" if online else "#DC2626"
            dot_class = "va-status-dot va-status-dot-live" if online else "va-status-dot va-status-dot-down"
            state = "Online" if online else "Offline"
            with column:
                with st.container(border=True):
                    st.caption(label)
                    st.markdown(
                        f"<div style='display:flex;align-items:center;gap:10px;margin:4px 0 8px'>"
                        f"<span class='{dot_class}' style='background:{color};width:10px;height:10px'></span>"
                        f"<span class='va-score-value' style='font-size:1.65rem;color:{color};margin:0'>{state}</span>"
                        f"<span class='va-pill' style='background:{color}16;color:{color};border:1px solid {color}40;margin-left:auto'>"
                        f"{latency_ms} ms</span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                    st.caption(f"{path} · {response.get('status', 'No response') if online else 'Unavailable'}")
                    if error_message:
                        st.caption("The service did not return a healthy response.")

    if st.button("Refresh", type="primary"):
        st.rerun()
    st.caption(f"Backend: {API_URL}")
