import html
import json
from collections import Counter
from urllib.error import HTTPError, URLError

import streamlit as st

from frontend.utils import (
    call_api,
    donut_breakdown_chart,
    page_header,
    scenario_delta_chart,
    va_loader,
)


PRIORITY_COLORS = {"High": "#DC2626", "Medium": "#D97706", "Low": "#15803D"}


AGENT_HINTS = {
    "finance": "Runway coverage, burn rate, break-even timing, and funding-gap math.",
    "research": "Market conditions, competitor dynamics, regulations, and grounded evidence.",
    "what_if": "Simulate changes like adding engineers, extending runway, or shifting launch timelines.",
}

AGENT_EXAMPLES = {
    "finance": [
        "Will our runway cover the target launch?",
        "What is our estimated funding gap before break-even?",
    ],
    "research": [
        "What regulations or compliance hurdles affect this market?",
        "Who are the strongest incumbents and how saturated is this space?",
    ],
    "what_if": [
        "What if we add two engineers?",
        "What if we extend our runway by 6 months?",
    ],
}


def _detail(error: HTTPError) -> str:
    try:
        payload = json.loads(error.read().decode("utf-8"))
        detail = payload.get("detail", "Request failed")
        return detail if isinstance(detail, str) else json.dumps(detail)
    except (ValueError, UnicodeDecodeError, AttributeError):
        return "Request failed"


def _priority(value):
    color = PRIORITY_COLORS.get(value, "#667085")
    safe_color = html.escape(color)
    return (
        f"<span class='va-pill' style='background:{safe_color}16;color:{safe_color};"
        f"border:1px solid {safe_color}40;padding:2px 9px;font-size:0.72rem'>"
        f"{html.escape(str(value or 'Unspecified'))}</span>"
    )


def _recommendation_card(item):
    with st.container(border=True):
        st.markdown(f"### {html.escape(str(item.get('title') or 'Recommendation'))}")
        st.markdown(
            f"<span style='color:#667085;font-size:0.84rem;font-weight:600'>"
            f"{html.escape(str(item.get('category') or 'Uncategorized'))}</span> &nbsp; {_priority(item.get('priority'))}",
            unsafe_allow_html=True,
        )
        if item.get("problem"):
            st.markdown(f"**Problem**  \n{item['problem']}")
        if item.get("action"):
            st.markdown(f"**Action**  \n{item['action']}")
        if item.get("expected_outcome"):
            st.markdown(f"**Expected outcome**  \n{item['expected_outcome']}")


def _mitigation_card(item):
    with st.container(border=True):
        st.markdown(f"### {html.escape(str(item.get('risk') or 'Risk'))}")
        source_text = f" · {html.escape(str(item.get('priority_source')))}" if item.get("priority_source") else ""
        st.markdown(
            f"<span style='color:#667085;font-size:0.84rem;font-weight:600'>"
            f"{html.escape(str(item.get('category') or 'Uncategorized'))}{source_text}</span> &nbsp; {_priority(item.get('priority'))}",
            unsafe_allow_html=True,
        )
        if item.get("strategy"):
            st.markdown(f"**Strategy**  \n{item['strategy']}")
        if item.get("action_steps"):
            st.markdown("**Action steps**")
            for step in item["action_steps"]:
                st.markdown(f"- {step}")
        if item.get("expected_outcome"):
            st.markdown(f"**Expected outcome**  \n{item['expected_outcome']}")
        if item.get("success_metric"):
            st.markdown(f"**Success metric**  \n{item['success_metric']}")


def _action_card(track, title, action, priority, outcome, success_metric=None):
    """Render one readable action without forcing long text into a table."""
    with st.container(border=True):
        st.markdown(
            f"<div class='va-output-kicker'>{html.escape(str(track))} · {_priority(priority)}</div>",
            unsafe_allow_html=True,
        )
        st.markdown(f"### {html.escape(str(title or 'Action'))}")
        if action:
            st.markdown(f"**Action**  \n{action}")
        if outcome:
            st.markdown(f"**Expected outcome**  \n{outcome}")
        if success_metric:
            st.markdown(f"**Success metric**  \n{success_metric}")


def _render_result(payload):
    recommendations = payload.get("recommendations") or {}
    mitigations = payload.get("mitigations") or {}
    items = recommendations.get("recommendations") or []
    mitigation_items = mitigations.get("mitigations") or []

    st.markdown("<p class='va-section-label'>Milestone 3 · V2-based strategy</p>", unsafe_allow_html=True)
    st.caption(f"Assessment #{payload.get('assessment_id', 'unknown')} · Analysis #{payload.get('analysis_id', 'unknown')}")

    priority_counts = Counter(
        str(entry.get("priority") or "Unspecified")
        for entry in (list(items) + list(mitigation_items))
        if isinstance(entry, dict)
    )

    if recommendations.get("summary") or priority_counts:
        top_left, top_right = st.columns([1.45, 0.95])
        with top_left:
            if recommendations.get("summary"):
                with st.container(border=True):
                    st.subheader("Executive Direction")
                    st.write(recommendations["summary"])
                    stat_cols = st.columns(2)
                    with stat_cols[0]:
                        st.markdown(
                            f"<div class='va-stat'><div class='va-stat-label'>Recommendations</div>"
                            f"<div class='va-stat-value'>{len(items)}</div></div>",
                            unsafe_allow_html=True,
                        )
                    with stat_cols[1]:
                        st.markdown(
                            f"<div class='va-stat'><div class='va-stat-label'>Risk Mitigations</div>"
                            f"<div class='va-stat-value'>{len(mitigation_items)}</div></div>",
                            unsafe_allow_html=True,
                        )
        with top_right:
            if priority_counts:
                with st.container(border=True):
                    donut_breakdown_chart(
                        "Priority Split",
                        list(priority_counts.items()),
                        color_map={**PRIORITY_COLORS, "Unspecified": "#6B7280"},
                        height=210,
                    )

    st.subheader("Recommendations")
    if items:
        for item in items:
            _recommendation_card(item)
    else:
        st.info("No recommendations were returned.")

    roadmap = recommendations.get("execution_roadmap") or []
    if roadmap:
        st.subheader("Execution Roadmap")
        for index, step in enumerate(roadmap, 1):
            st.markdown(f"**{index}.** {step}")
        st.caption("The backend currently supplies roadmap steps as text; no separate timeline or milestone fields are exposed.")

    st.subheader("Action Plan")
    action_count = 0
    for item in items:
        action_count += 1
        _action_card(
            "Recommendation",
            item.get("title"),
            item.get("action"),
            item.get("priority"),
            item.get("expected_outcome"),
        )
    for item in mitigation_items:
        action_count += 1
        _action_card(
            "Mitigation",
            item.get("risk"),
            " ".join(item.get("action_steps") or []),
            item.get("priority"),
            item.get("expected_outcome"),
            item.get("success_metric"),
        )
    if not action_count:
        st.info("No recommendation or mitigation actions were returned.")

    st.subheader("Risk Mitigations")
    if mitigation_items:
        for item in mitigation_items:
            _mitigation_card(item)
    else:
        st.info("No mitigations were returned for the current V2 assessment.")

    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("Recommendation Assumptions")
            for item in recommendations.get("assumptions") or ["None identified"]:
                st.markdown(f"- {item}")
    with right:
        with st.container(border=True):
            st.subheader("Information Needed")
            for item in recommendations.get("missing_information") or ["None identified"]:
                st.markdown(f"- {item}")


def _render_agent_response(payload, selected_agent):
    status = payload.get("status", "error")
    result = payload.get("result") or {}

    if status == "ambiguous":
        st.warning("This question needs a bit more detail for the selected specialist agent.")
        for item in payload.get("limitations") or []:
            st.caption(item)
        return
    if status == "error":
        st.error("The agent did not return a validated answer.")
        for item in payload.get("errors") or ["Unknown agent error"]:
            st.caption(item)
        return

    st.markdown(f"<p class='va-section-label'>Agent: {html.escape(str(selected_agent))} · Status: {html.escape(str(status))}</p>", unsafe_allow_html=True)
    if result.get("answer"):
        with st.container(border=True):
            st.subheader("Answer")
            st.write(result["answer"])

    if selected_agent == "finance":
        calculations = result.get("calculation_results") or {}
        table = result.get("calculation_table") or []
        if calculations:
            st.subheader("Calculations")
            st.json(calculations)
        if table:
            st.dataframe(table, width="stretch", hide_index=True)
        missing = result.get("missing_inputs") or []
    elif selected_agent == "research":
        claims = result.get("claims") or []
        if claims:
            st.subheader("Research Claims")
            for claim in claims:
                st.markdown(f"- {claim.get('claim', '')}")
                if claim.get("source_ids"):
                    st.caption("Sources: " + ", ".join(str(item) for item in claim["source_ids"]))
        sources = result.get("sources_used") or []
        if sources:
            st.subheader("Sources")
            for source in sources:
                title = source.get("title") or source.get("source_id") or "Source"
                url = source.get("url")
                if url:
                    st.markdown(f"- [{html.escape(str(title))}]({url})")
                else:
                    st.markdown(f"- {html.escape(str(title))}")
                if source.get("supporting_excerpt"):
                    st.caption(source["supporting_excerpt"])
        missing = result.get("missing_information") or []
    else:
        before = result.get("before_scores") or {}
        after = result.get("after_scores") or {}
        if before or after:
            st.subheader("Scenario Comparison")
            delta_pills = []
            for key, label, lower_is_better in (
                ("overall_risk_score", "Risk", True),
                ("feasibility_score", "Feasibility", False),
                ("success_probability", "Success Index", False),
            ):
                b_val, a_val = before.get(key), after.get(key)
                if isinstance(b_val, (int, float)) and isinstance(a_val, (int, float)):
                    diff = a_val - b_val
                    good = (diff < 0) if lower_is_better else (diff > 0)
                    color = "#64748B" if diff == 0 else ("#15803D" if good else "#DC2626")
                    sign = "+" if diff > 0 else ""
                    delta_pills.append(
                        f"<span class='va-delta-pill' style='background:{color}16;color:{color};border:1px solid {color}40'>"
                        f"{html.escape(label)}: {sign}{diff:.0f} pts</span>"
                    )
            if delta_pills:
                st.markdown(f"<div class='va-delta-row'>{''.join(delta_pills)}</div>", unsafe_allow_html=True)
            with st.container(border=True):
                scenario_delta_chart(before, after)
            rows = []
            for key in ("overall_risk_score", "feasibility_score", "success_probability"):
                rows.append({"Metric": key.replace("_", " ").title(), "Before": before.get(key), "After": after.get(key)})
            st.dataframe(rows, width="stretch", hide_index=True)
        if result.get("applied_modifications"):
            st.caption("Applied changes: " + ", ".join(f"{key} = {value}" for key, value in result["applied_modifications"].items()))
        report = result.get("modification_report") or []
        if report:
            st.subheader("Scenario changes")
            st.dataframe(report, width="stretch", hide_index=True)
        if result.get("changed_metrics"):
            st.caption("Changed metrics: " + ", ".join(result["changed_metrics"]))
        unavailable = result.get("score_unavailable_reasons") or {}
        if unavailable:
            for metric, reasons in unavailable.items():
                if reasons:
                    st.warning(f"{metric.title()} score unavailable: " + "; ".join(str(reason) for reason in reasons))
        for explanation in result.get("explanations") or []:
            st.markdown(f"- {explanation}")
        missing = result.get("missing_inputs") or []

    limitations = list(dict.fromkeys((payload.get("limitations") or []) + (result.get("limitations") or [])))
    if missing:
        st.warning("Missing information: " + ", ".join(str(item) for item in missing))
    if limitations:
        with st.expander("Limitations", expanded=status == "ungrounded"):
            for item in limitations:
                st.markdown(f"- {item}")


def _agent_error(error: HTTPError) -> str:
    return _detail(error)


def page_strategy():
    page_header(
        "Recommendations & Mitigations",
        "Generate and review V2-based strategic recommendations, roadmaps, and specialist LangGraph agents.",
    )
    project_id = st.number_input(
        "Project ID",
        min_value=1,
        step=1,
        value=int(st.session_state.get("current_project_id") or 1),
        key="strategy_project_id",
    )

    tab_strategy, tab_roadmap, tab_agents = st.tabs([
        "Strategy & Mitigations",
        "Project Roadmap",
        "LangGraph Agents",
    ])

    with tab_strategy:
        generate_col, load_col = st.columns(2)
        generate = generate_col.button("Generate recommendations", type="primary", use_container_width=True)
        load_latest = load_col.button("Load latest saved", use_container_width=True)
        if generate or load_latest:
            method = "POST" if generate else "GET"
            try:
                with va_loader("Generating recommendations and mitigations..." if generate else "Loading saved strategy..."):
                    payload = call_api(
                        f"/milestone3/projects/{int(project_id)}/recommendations-mitigations",
                        method,
                        timeout=120 if generate else 15,
                    )
                st.session_state["strategy_last_payload"] = payload
                st.session_state["strategy_last_project_id"] = int(project_id)
            except HTTPError as error:
                if error.code == 400:
                    st.warning(_detail(error))
                elif error.code == 404:
                    st.info("No saved recommendations exist for this project yet. Generate them after completing Assessment V2.")
                elif error.code in (502, 504):
                    st.error(f"Milestone 3 generation is temporarily unavailable: {_detail(error)}")
                else:
                    st.error(f"Backend error {error.code}: {_detail(error)}")
            except TimeoutError:
                st.error("The request timed out. Try loading the latest saved result later.")
            except URLError:
                st.error("Could not reach the backend.")
            except json.JSONDecodeError:
                st.error("The backend returned an invalid JSON response.")

        if st.session_state.get("strategy_last_project_id") == int(project_id) and st.session_state.get("strategy_last_payload"):
            _render_result(st.session_state["strategy_last_payload"])

    with tab_roadmap:
        st.caption("Generate a practical roadmap from the project and latest available Assessment V2 context, or load the saved version.")
        roadmap_generate, roadmap_load = st.columns(2)
        create_roadmap = roadmap_generate.button("Generate roadmap", use_container_width=True)
        load_roadmap = roadmap_load.button("Load saved roadmap", use_container_width=True)
        if create_roadmap or load_roadmap:
            try:
                with va_loader("Generating roadmap..." if create_roadmap else "Loading roadmap..."):
                    roadmap_payload = call_api(
                        f"/projects/{int(project_id)}/roadmap",
                        "POST" if create_roadmap else "GET",
                        timeout=120 if create_roadmap else 15,
                    )
                st.session_state["roadmap_last_payload"] = roadmap_payload
                st.session_state["roadmap_last_project_id"] = int(project_id)
            except HTTPError as error:
                if error.code == 404:
                    st.info("No saved roadmap exists for this project yet. Generate one first.")
                elif error.code in (502, 504):
                    st.error(f"Roadmap generation is temporarily unavailable: {_detail(error)}")
                else:
                    st.error(f"Roadmap request failed ({error.code}): {_detail(error)}")
            except (TimeoutError, URLError):
                st.error("Could not reach the roadmap service. Try again later.")
            except json.JSONDecodeError:
                st.error("The backend returned an invalid roadmap response.")

        if st.session_state.get("roadmap_last_project_id") == int(project_id) and st.session_state.get("roadmap_last_payload"):
            roadmap_payload = st.session_state["roadmap_last_payload"]
            roadmap = roadmap_payload.get("roadmap") or {}
            if roadmap.get("summary"):
                with st.container(border=True):
                    st.write(roadmap["summary"])
            for index, phase in enumerate(roadmap.get("phases") or [], 1):
                with st.container(border=True):
                    st.markdown(f"<span class='va-sec-tag'>Phase 0{index}</span>", unsafe_allow_html=True)
                    st.markdown(f"**{phase.get('title', 'Roadmap step')}**")
                    if phase.get("goal"):
                        st.write(phase["goal"])
                    for action in phase.get("action_steps") or []:
                        st.markdown(f"- {action}")
                    if phase.get("deliverable"):
                        st.caption(f"Deliverable: {phase['deliverable']}")
                    if phase.get("completion_check"):
                        st.caption(f"Completion check: {phase['completion_check']}")
            for label, values in (("Assumptions", roadmap.get("assumptions")), ("Information needed", roadmap.get("missing_information"))):
                if values:
                    with st.expander(label):
                        for value in values:
                            st.markdown(f"- {value}")

    with tab_agents:
        st.caption("Choose the specialist for each question. The backend dispatches the selected agent directly.")
        agent_labels = {"Finance": "finance", "Research": "research", "What-If": "what_if"}
        agent_label = st.selectbox("Agent", list(agent_labels), key="agent_selection")
        selected_agent = agent_labels[agent_label]
        st.caption(f"Focus: {AGENT_HINTS[selected_agent]}")
        examples = AGENT_EXAMPLES.get(selected_agent, [])
        if examples:
            ex_cols = st.columns(len(examples))
            for idx, (col, prompt_text) in enumerate(zip(ex_cols, examples)):
                if col.button(f"Try: {prompt_text}", key=f"agent_example_{selected_agent}_{idx}", use_container_width=True):
                    st.session_state["agent_question"] = prompt_text
                    st.rerun()
        question = st.text_area(
            "Question",
            placeholder="Examples: Will our runway cover the target launch? · What if we add two engineers? · What regulations affect this market?",
            max_chars=4000,
            key="agent_question",
        )
        trimmed_len = len(question.strip())
        st.caption(f"{trimmed_len}/4000 characters" + (" · Ready to ask" if 1 <= trimmed_len <= 4000 else " · Enter a question to enable"))
        valid_question = 1 <= trimmed_len <= 4000
        if st.button("Ask agent", type="primary", disabled=not valid_question):
            try:
                with va_loader("Running the agent workflow..."):
                    response = call_api(
                        f"/milestone3/projects/{int(project_id)}/agent-question",
                        "POST",
                        {"agent": selected_agent, "question": question.strip()},
                        timeout=120,
                    )
                st.session_state["agent_last_response"] = response
                st.session_state["agent_last_selected"] = selected_agent
                st.session_state["agent_last_project_id"] = int(project_id)
            except HTTPError as error:
                if error.code == 409:
                    st.warning(f"Agent context is not ready: {_agent_error(error)}")
                elif error.code in (502, 504):
                    st.error(f"The agent workflow could not complete: {_agent_error(error)}")
                else:
                    st.error(f"Backend error {error.code}: {_agent_error(error)}")
            except TimeoutError:
                st.error("The agent request timed out. Try again with a narrower question.")
            except URLError:
                st.error("Could not reach the backend.")
            except json.JSONDecodeError:
                st.error("The backend returned an invalid agent response.")

        if (
            st.session_state.get("agent_last_project_id") == int(project_id)
            and st.session_state.get("agent_last_response")
        ):
            _render_agent_response(
                st.session_state["agent_last_response"],
                st.session_state.get("agent_last_selected", selected_agent),
            )
