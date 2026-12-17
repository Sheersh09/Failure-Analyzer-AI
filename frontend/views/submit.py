# From Uiverse.io by vinodjangid07 - https://uiverse.io/vinodjangid07/dangerous-pug-9
# MIT License, Copyright (c) vinodjangid07 (Vinod Jangid)

import json
from urllib.error import HTTPError, URLError

import streamlit as st

from frontend.utils import call_api, page_header, show_analysis, va_loader

UNKNOWN = "Not known yet"

PROJECT_TYPES = ["Startup", "Business plan", "Hackathon", "College project", "Innovation concept", UNKNOWN]
INDUSTRIES = [
    "Technology", "Healthcare", "Education", "Finance", "Agriculture",
    "E-commerce / Retail", "Manufacturing", "Transportation / Logistics",
    "Energy", "Entertainment / Media", "Other", UNKNOWN,
]
CUSTOMER_TYPES = ["B2B", "B2C", "B2G", "Internal / Academic", UNKNOWN]
GEO_SCOPES = ["Global", "Country", "Region / State", "City", UNKNOWN]
BUSINESS_MODELS = [
    "Subscription", "One-time sale", "Marketplace", "Free with ads",
    "Freemium", "Not decided", UNKNOWN,
]
BUDGET_OPTIONS = ["Amount", "None", UNKNOWN]
CURRENCIES = ["Select currency", "USD", "INR", "EUR", "GBP", "Other"]
RUNWAY_OPTIONS = ["Enter months", UNKNOWN]
STAGES = ["Not known yet", "Idea", "Prototype", "MVP", "Live", "Revenue"]
COMMITMENTS = ["Not known yet", "Full-time", "Part-time", "Student"]
TEAM_SIZE_OPTIONS = ["Not known yet", "Enter team size"]
LAUNCH_OPTIONS = ["Not known yet", "Enter months"]
TEAM_ROLES = ["Engineering", "Domain", "Sales/Marketing", "Operations"]
COMPETITOR_OPTIONS = ["Enter competitors", "No known competitors", UNKNOWN]

_UIVERSE_NEXT_HTML = """
<button type="button" class="va-uiverse-next-btn" aria-label="Next section">
  <span class="va-uiverse-next-text">Next</span>
  <svg class="va-uiverse-next-arrow" viewBox="0 0 448 512" height="1em" xmlns="http://www.w3.org/2000/svg"><path d="M438.6 278.6c12.5-12.5 12.5-32.8 0-45.3l-160-160c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3L338.8 224 32 224c-17.7 0-32 14.3-32 32s14.3 32 32 32l306.7 0L233.4 393.4c-12.5 12.5-12.5 32.8 0 45.3s32.8 12.5 45.3 0l160-160z"></path></svg>
</button>
"""

_UIVERSE_NEXT_CSS = """
.va-uiverse-next-btn {
  width: 120px;
  height: 30px;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: 12px;
  cursor: pointer;
  border: 3px solid #4F46E5;
  background-color: #EEF2FF;
  box-shadow: 2px 2px 10px rgba(79, 70, 229, 0.18);
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  font-weight: 600;
}

.va-uiverse-next-text {
  width: 70%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #4F46E5;
  color: #FFFFFF;
}

.va-uiverse-next-arrow path {
  fill: #4F46E5;
}

.va-uiverse-next-btn:hover .va-uiverse-next-arrow {
  animation: va-uiverse-slide-in-left 0.6s cubic-bezier(0.250, 0.460, 0.450, 0.940) both;
}

@keyframes va-uiverse-slide-in-left {
  0% {
    transform: translateX(-8px);
    opacity: 0;
  }

  100% {
    transform: translateX(0px);
    opacity: 1;
  }
}

.va-uiverse-next-btn:active {
  transform: scale(0.97);
}
"""

_UIVERSE_NEXT_JS = """
export default function(component) {
  const { parentElement, setTriggerValue } = component;
  const btn = parentElement.querySelector(".va-uiverse-next-btn");
  if (btn) {
    btn.onclick = () => {
      setTriggerValue("clicked", true);
    };
  }
}
"""

_uiverse_next_component = st.components.v2.component(
    "va_uiverse_next_button",
    html=_UIVERSE_NEXT_HTML,
    css=_UIVERSE_NEXT_CSS,
    js=_UIVERSE_NEXT_JS,
)


def _error_detail(error: HTTPError) -> str:
    try:
        return json.loads(error.read().decode("utf-8")).get("detail", "Request failed")
    except (ValueError, UnicodeDecodeError, AttributeError):
        return "Request failed"


def _index(options: list[str], value: str | None) -> int:
    try:
        return options.index(value) if value is not None else 0
    except ValueError:
        return 0


def _parse_competitors(competitor_choice: str, competitor_text: str | None) -> list[str]:
    known_competitors = []
    if competitor_choice == "Enter competitors":
        for line in (competitor_text or "").splitlines():
            name, separator, url = line.partition("|")
            name, url = name.strip(), url.strip()
            if name:
                known_competitors.append(f"{name} ({url})" if separator and url else name)
    return known_competitors


def _validate_section(step: int, draft: dict) -> list[str]:
    errors = []
    if step == 1:
        if not (draft.get("project_name") or "").strip():
            errors.append("Project name is required")
        if not draft.get("description_unknown") and len((draft.get("description_text") or "").strip()) < 50:
            errors.append("Description must be at least 50 characters")
        if not draft.get("problem_unknown") and not (draft.get("problem_text") or "").strip():
            errors.append("Problem being solved must not be blank")
        if not draft.get("solution_unknown") and not (draft.get("solution_text") or "").strip():
            errors.append("Proposed solution must not be blank")
    elif step == 2:
        if draft.get("industry_choice") == "Other" and not (draft.get("industry_other") or "").strip():
            errors.append("Specify the industry")
        if not draft.get("audience_unknown") and not (draft.get("audience_text") or "").strip():
            errors.append("Target audience must not be blank")
        if draft.get("geographic_scope") in {"Country", "Region / State", "City"} and not (draft.get("location") or "").strip():
            errors.append("Enter the location")
    elif step == 3:
        if draft.get("budget_status") == "Amount":
            budget = draft.get("budget")
            if budget is None or budget <= 0:
                errors.append("Enter a budget greater than 0, or choose None / Not known yet")
            currency_choice = draft.get("currency_choice")
            resolved_currency = (
                (draft.get("currency_other") or "").strip() or None
                if currency_choice == "Other"
                else (None if currency_choice in (None, "Select currency") else currency_choice)
            )
            if not resolved_currency:
                errors.append("Select or enter a currency for the budget")
    elif step == 4:
        competitor_choice = draft.get("competitor_choice", "Enter competitors")
        if competitor_choice == "Enter competitors" and not _parse_competitors(competitor_choice, draft.get("competitor_text")):
            errors.append("Enter at least one competitor, or choose another competitor option")
    return errors


def page_submit():
    page_header(
        "Submit Your Project",
        "Fill in what you know section by section. Mark anything unknown using the checkboxes.",
    )

    if "submit_step" not in st.session_state:
        st.session_state["submit_step"] = 1
    step = int(st.session_state["submit_step"])
    draft = st.session_state.setdefault(
        "submit_data",
        {
            "project_name": "",
            "project_type": PROJECT_TYPES[0],
            "description_unknown": False,
            "description_text": "",
            "problem_unknown": False,
            "problem_text": "",
            "solution_unknown": False,
            "solution_text": "",
            "industry_choice": INDUSTRIES[0],
            "industry_other": "",
            "target_customers": CUSTOMER_TYPES[0],
            "audience_unknown": False,
            "audience_text": "",
            "geographic_scope": GEO_SCOPES[0],
            "location": "",
            "business_model": BUSINESS_MODELS[0],
            "budget_status": BUDGET_OPTIONS[0],
            "budget": 0.0,
            "currency_choice": CURRENCIES[0],
            "currency_other": "",
            "runway_status": RUNWAY_OPTIONS[0],
            "runway_months": 0,
            "current_stage": STAGES[0],
            "founder_commitment": COMMITMENTS[0],
            "team_size_status": TEAM_SIZE_OPTIONS[0],
            "team_size": 1,
            "launch_status": LAUNCH_OPTIONS[0],
            "target_launch_months": 1,
            "team_roles_covered": [],
            "competitor_choice": COMPETITOR_OPTIONS[0],
            "competitor_text": "",
        },
    )

    stepper_slot = st.empty()

    if step == 1:
        with st.container(border=True):
            st.markdown("<span class='va-sec-tag'>Step 01 of 04</span>", unsafe_allow_html=True)
            st.subheader("Section 1 — Project Basics")
            draft["project_name"] = st.text_input("Project name *", value=draft.get("project_name", ""))
            draft["project_type"] = st.selectbox(
                "Project type",
                PROJECT_TYPES,
                index=_index(PROJECT_TYPES, draft.get("project_type")),
            )
            draft["description_unknown"] = st.checkbox(
                "Description not known yet",
                value=bool(draft.get("description_unknown")),
            )
            if not draft["description_unknown"]:
                draft["description_text"] = st.text_area(
                    "Description (minimum 50 characters)",
                    value=draft.get("description_text", ""),
                )
                char_count = len(draft["description_text"].strip())
                st.caption(
                    f"{char_count}/50 minimum characters"
                    + (" · Ready" if char_count >= 50 else " · Add more detail")
                )
            draft["problem_unknown"] = st.checkbox(
                "Problem being solved not known yet",
                value=bool(draft.get("problem_unknown")),
            )
            if not draft["problem_unknown"]:
                draft["problem_text"] = st.text_area(
                    "Problem being solved",
                    value=draft.get("problem_text", ""),
                )
            draft["solution_unknown"] = st.checkbox(
                "Proposed solution not known yet",
                value=bool(draft.get("solution_unknown")),
            )
            if not draft["solution_unknown"]:
                draft["solution_text"] = st.text_area(
                    "Proposed solution",
                    value=draft.get("solution_text", ""),
                )

    elif step == 2:
        with st.container(border=True):
            st.markdown("<span class='va-sec-tag'>Step 02 of 04</span>", unsafe_allow_html=True)
            st.subheader("Section 2 — Market & Customers")
            draft["industry_choice"] = st.selectbox(
                "Industry / sector",
                INDUSTRIES,
                index=_index(INDUSTRIES, draft.get("industry_choice")),
            )
            if draft["industry_choice"] == "Other":
                draft["industry_other"] = st.text_input(
                    "Specify the industry",
                    value=draft.get("industry_other", ""),
                )
            draft["target_customers"] = st.selectbox(
                "Target customers",
                CUSTOMER_TYPES,
                index=_index(CUSTOMER_TYPES, draft.get("target_customers")),
            )
            draft["audience_unknown"] = st.checkbox(
                "Target audience not known yet",
                value=bool(draft.get("audience_unknown")),
            )
            if not draft["audience_unknown"]:
                draft["audience_text"] = st.text_area(
                    "Target audience description",
                    value=draft.get("audience_text", ""),
                )
            draft["geographic_scope"] = st.selectbox(
                "Geographic scope",
                GEO_SCOPES,
                index=_index(GEO_SCOPES, draft.get("geographic_scope")),
            )
            if draft["geographic_scope"] in {"Country", "Region / State", "City"}:
                draft["location"] = st.text_input("Location", value=draft.get("location", ""))

    elif step == 3:
        with st.container(border=True):
            st.markdown("<span class='va-sec-tag'>Step 03 of 04</span>", unsafe_allow_html=True)
            st.subheader("Section 3 — Business & Resources")
            draft["business_model"] = st.selectbox(
                "Business model",
                BUSINESS_MODELS,
                index=_index(BUSINESS_MODELS, draft.get("business_model")),
            )
            draft["budget_status"] = st.selectbox(
                "Budget",
                BUDGET_OPTIONS,
                index=_index(BUDGET_OPTIONS, draft.get("budget_status")),
            )
            if draft["budget_status"] == "Amount":
                amount_col, currency_col = st.columns([2, 1])
                with amount_col:
                    draft["budget"] = st.number_input(
                        "Budget amount",
                        min_value=0.0,
                        step=100.0,
                        value=float(draft.get("budget") or 0.0),
                    )
                with currency_col:
                    draft["currency_choice"] = st.selectbox(
                        "Currency",
                        CURRENCIES,
                        index=_index(CURRENCIES, draft.get("currency_choice")),
                    )
                if draft["currency_choice"] == "Other":
                    draft["currency_other"] = st.text_input(
                        "Enter currency code",
                        value=draft.get("currency_other", ""),
                    )

            draft["runway_status"] = st.selectbox(
                "Runway / timeline",
                RUNWAY_OPTIONS,
                index=_index(RUNWAY_OPTIONS, draft.get("runway_status")),
            )
            if draft["runway_status"] == "Enter months":
                draft["runway_months"] = st.number_input(
                    "Months",
                    min_value=0,
                    step=1,
                    value=int(draft.get("runway_months") or 0),
                )

            st.markdown("**Assessment inputs**")
            stage_col, commitment_col = st.columns(2)
            with stage_col:
                draft["current_stage"] = st.selectbox(
                    "Current stage",
                    STAGES,
                    index=_index(STAGES, draft.get("current_stage")),
                )
            with commitment_col:
                draft["founder_commitment"] = st.selectbox(
                    "Founder commitment",
                    COMMITMENTS,
                    index=_index(COMMITMENTS, draft.get("founder_commitment")),
                )
            team_col, launch_col = st.columns(2)
            with team_col:
                draft["team_size_status"] = st.selectbox(
                    "Team size",
                    TEAM_SIZE_OPTIONS,
                    index=_index(TEAM_SIZE_OPTIONS, draft.get("team_size_status")),
                )
                if draft["team_size_status"] == "Enter team size":
                    draft["team_size"] = st.number_input(
                        "Number of team members",
                        min_value=1,
                        step=1,
                        value=max(1, int(draft.get("team_size") or 1)),
                    )
            with launch_col:
                draft["launch_status"] = st.selectbox(
                    "Target launch",
                    LAUNCH_OPTIONS,
                    index=_index(LAUNCH_OPTIONS, draft.get("launch_status")),
                )
                if draft["launch_status"] == "Enter months":
                    draft["target_launch_months"] = st.number_input(
                        "Months until launch",
                        min_value=1,
                        step=1,
                        value=max(1, int(draft.get("target_launch_months") or 1)),
                    )
            draft["team_roles_covered"] = st.multiselect(
                "Team roles currently covered",
                TEAM_ROLES,
                default=list(draft.get("team_roles_covered") or []),
                help="Optional inputs used by Assessment V2 scoring.",
            )

    else:
        with st.container(border=True):
            st.markdown("<span class='va-sec-tag'>Step 04 of 04</span>", unsafe_allow_html=True)
            st.subheader("Section 4 — Competitors")
            draft["competitor_choice"] = st.selectbox(
                "Known competitors",
                COMPETITOR_OPTIONS,
                index=_index(COMPETITOR_OPTIONS, draft.get("competitor_choice")),
            )
            if draft["competitor_choice"] == "Enter competitors":
                draft["competitor_text"] = st.text_area(
                    "One per line: Name | website URL",
                    value=draft.get("competitor_text", ""),
                )

    steps_state = [
        (1, "Basics", not _validate_section(1, draft)),
        (2, "Market", not _validate_section(2, draft)),
        (3, "Resources", not _validate_section(3, draft)),
        (4, "Competitors", not _validate_section(4, draft)),
    ]
    done_count = sum(1 for _, _, ok in steps_state if ok)
    chips_html = "".join(
        f"<div class='va-step-chip {'done' if ok else ''}' "
        f"style='{'border-color:#4F46E5;box-shadow:0 0 0 2px rgba(79,70,229,0.14)' if num == step else ''}'>"
        f"<span class='va-step-num'>{'✓' if ok else num}</span>"
        f"<span>{label}</span>"
        f"</div>"
        for num, label, ok in steps_state
    )
    stepper_slot.markdown(
        f"<p class='va-section-label'>Section {step} of 4 · {done_count}/4 sections ready</p>"
        f"<div class='va-stepper'>{chips_html}</div>",
        unsafe_allow_html=True,
    )

    if step < 4:
        if step > 1:
            prev_col, next_col = st.columns([1, 4])
            with prev_col:
                if st.button("← Previous", key=f"submit_prev_step_{step}", use_container_width=True):
                    st.session_state["submit_step"] = step - 1
                    st.rerun()
            with next_col:
                next_trigger = _uiverse_next_component(
                    key=f"submit_next_step_{step}",
                    on_clicked_change=lambda: None,
                )
        else:
            next_trigger = _uiverse_next_component(
                key=f"submit_next_step_{step}",
                on_clicked_change=lambda: None,
            )
        if next_trigger.get("clicked"):
            step_errors = _validate_section(step, draft)
            if step_errors:
                st.error("Please fix: " + ", ".join(step_errors))
                return
            st.session_state["submit_step"] = step + 1
            st.rerun()
        return

    prev_col, submit_col = st.columns([1, 3])
    with prev_col:
        if st.button("← Previous", key="submit_prev_step_4", use_container_width=True):
            st.session_state["submit_step"] = 3
            st.rerun()
    with submit_col:
        submitted = st.button("Save and analyze", type="primary", use_container_width=True)

    if not submitted:
        return

    all_errors = []
    for s in (1, 2, 3, 4):
        all_errors.extend(_validate_section(s, draft))
    if all_errors:
        st.error("Please fix: " + ", ".join(all_errors))
        return

    project_name = draft["project_name"].strip()
    description = UNKNOWN if draft["description_unknown"] else draft["description_text"]
    problem = UNKNOWN if draft["problem_unknown"] else draft["problem_text"]
    solution = UNKNOWN if draft["solution_unknown"] else draft["solution_text"]
    industry = draft["industry_other"] if draft["industry_choice"] == "Other" else draft["industry_choice"]
    audience = UNKNOWN if draft["audience_unknown"] else draft["audience_text"]
    geographic_scope = draft["geographic_scope"]
    location = (
        draft["location"].strip()
        if geographic_scope in {"Country", "Region / State", "City"} and draft.get("location")
        else None
    )

    budget_status = draft["budget_status"]
    budget = draft["budget"] if budget_status == "Amount" else None
    currency = None
    if budget_status == "Amount":
        currency_choice = draft["currency_choice"]
        if currency_choice == "Other":
            currency = (draft.get("currency_other") or "").strip() or None
        elif currency_choice != "Select currency":
            currency = currency_choice

    runway_status = draft["runway_status"]
    runway_months = int(draft["runway_months"]) if runway_status == "Enter months" and draft.get("runway_months") is not None else None
    team_size = int(draft["team_size"]) if draft["team_size_status"] == "Enter team size" and draft.get("team_size") is not None else None
    target_launch_months = int(draft["target_launch_months"]) if draft["launch_status"] == "Enter months" and draft.get("target_launch_months") is not None else None
    competitor_choice = draft["competitor_choice"]
    known_competitors = _parse_competitors(competitor_choice, draft.get("competitor_text"))

    submission = {
        "project_name": project_name,
        "project_type": draft["project_type"],
        "description": description,
        "problem_being_solved": problem,
        "proposed_solution": solution,
        "industry": industry,
        "target_customers": draft["target_customers"],
        "target_audience_description": audience,
        "geographic_scope": geographic_scope,
        "location": location,
        "business_model": draft["business_model"],
        "budget": budget,
        "budget_currency": currency,
        "budget_status": budget_status,
        "runway_months": runway_months,
        "runway_status": runway_status,
        "known_competitors": known_competitors,
        "current_stage": None if draft["current_stage"] == UNKNOWN else draft["current_stage"],
        "team_size": team_size,
        "team_roles_covered": draft["team_roles_covered"] or None,
        "founder_commitment": None if draft["founder_commitment"] == UNKNOWN else draft["founder_commitment"],
        "target_launch_months": target_launch_months,
        "competitors_status": (
            "unknown" if competitor_choice == UNKNOWN
            else "none" if competitor_choice == "No known competitors"
            else "provided"
        ),
    }

    try:
        with va_loader("Saving project..."):
            saved = call_api("/projects", "POST", submission)
        project_id = saved.get("id") or saved.get("project_id")
        if project_id is None:
            st.error("Project was saved, but the response did not include a project ID.")
            return
        st.session_state["current_project_id"] = project_id
        st.session_state["current_project_name"] = project_name
        st.success(f"Project #{project_id} saved.")
    except HTTPError as error:
        st.error(f"Backend error {error.code}: {_error_detail(error)}")
        return
    except TimeoutError:
        st.error("The request timed out. The backend may still be processing.")
        return
    except URLError:
        st.error("Could not reach the backend.")
        return
    except json.JSONDecodeError:
        st.error("The backend returned an invalid JSON response while saving the project.")
        return

    try:
        with va_loader("Generating analysis — this may take a few minutes..."):
            result = call_api(f"/projects/{project_id}/market-analysis", "POST")
        analysis = result.get("analysis", result)
        show_analysis(analysis, project_name=project_name)
        st.info("Next: open the Risk Assessment page to generate risk, SWOT and feasibility.")
    except HTTPError as error:
        st.error(
            f"Project #{project_id} was saved, but analysis could not be generated. "
            f"Backend error {error.code}: {_error_detail(error)} "
            "You can try again later from My Projects."
        )
    except TimeoutError:
        st.error(
            f"Project #{project_id} was saved, but analysis could not be generated "
            "because the request timed out. You can try again later from My Projects."
        )
    except URLError:
        st.error(
            f"Project #{project_id} was saved, but the backend could not generate "
            "the analysis. You can try again later from My Projects."
        )
    except json.JSONDecodeError:
        st.error(
            f"Project #{project_id} was saved, but the backend returned an invalid "
            "analysis response. You can try again later from My Projects."
        )
    except (KeyError, TypeError):
        st.error(
            f"Project #{project_id} was saved, but the backend response did not "
            "include usable analysis data. You can try again later from My Projects."
        )
