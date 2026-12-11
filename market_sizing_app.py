"""Streamlit interface for the market-sizing calculation engine."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ai_helper import explain_result, parse_question_locally, suggest_drivers
from engine import (
    calculate_range,
    calculate_tam,
    load_sector,
    sensitivity,
    validate_inputs,
)


SECTOR_PATH = Path(__file__).parent / "data" / "sectors" / "sample_sector.json"
INPUT_TYPES = ("Sourced", "Estimate", "Assumption", "AI estimate - unverified")


def _show_ai_result(result: dict, success_message: str) -> bool:
    if "error" in result:
        st.error(result["error"])
        return False
    model_used = result.get("model_used")
    if model_used:
        st.caption(f"AI model used: {model_used}")
    elif result.get("method_used"):
        st.caption(f"Extraction method: {result['method_used']}")
    if result.get("notice"):
        st.warning(result["notice"])
    st.success(success_message)
    return True


def _format_currency(value: float, currency: str) -> str:
    if abs(value) >= 1_000_000:
        return f"{currency} {value / 1_000_000:,.1f}M"
    if abs(value) >= 1_000:
        return f"{currency} {value / 1_000:,.1f}K"
    return f"{currency} {value:,.0f}"


def _reset_to_example() -> None:
    for key, default in (
        ("sector", sector_pack["sector"]),
        ("geography", sector_pack["geography"]),
        ("customer_segment", sector_pack["customer_segment"]),
        ("base_year", sector_pack["base_year"]),
        ("currency", sector_pack["currency"]),
        ("market_question", ""),
        (
            "number_of_target_customers",
            input_by_id["number_of_target_customers"]["value"],
        ),
        ("adoption_rate_percent", input_by_id["adoption_rate"]["value"] * 100),
        (
            "annual_spend_per_customer",
            input_by_id["annual_spend_per_customer"]["value"],
        ),
    ):
        st.session_state[key] = default
    for input_id, item in input_by_id.items():
        for suffix in ("source_name", "source_url", "source_date", "type", "notes"):
            st.session_state[f"{input_id}_{suffix}"] = item.get(suffix, "")


st.set_page_config(
    page_title="TAM Dashboard",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="collapsed",
)
sector_pack = load_sector(SECTOR_PATH)
input_by_id = {item["id"]: item for item in sector_pack["inputs"]}

for key, default in (
    ("sector", sector_pack["sector"]),
    ("geography", sector_pack["geography"]),
    ("customer_segment", sector_pack["customer_segment"]),
    ("base_year", sector_pack["base_year"]),
    ("currency", sector_pack["currency"]),
    ("market_question", ""),
):
    st.session_state.setdefault(key, default)

st.session_state.setdefault(
    "number_of_target_customers",
    int(input_by_id["number_of_target_customers"]["value"]),
)
st.session_state.setdefault(
    "adoption_rate_percent",
    float(input_by_id["adoption_rate"]["value"]) * 100,
)
st.session_state.setdefault(
    "annual_spend_per_customer",
    float(input_by_id["annual_spend_per_customer"]["value"]),
)
for input_id, item in input_by_id.items():
    for suffix in ("source_name", "source_url", "source_date", "type", "notes"):
        st.session_state.setdefault(
            f"{input_id}_{suffix}",
            item.get(suffix, ""),
        )

st.title("TAM dashboard", icon=":material/analytics:")
st.subheader("Describe your market")
question = st.text_area(
    "Enter a market-sizing question",
    key="market_question",
    placeholder=(
        "What is the annual TAM for commercial cleaning services "
        "for offices in the USA in 2025?"
    ),
)
st.caption(
    "Write one sentence in plain language. Common details are extracted locally "
    "without an API key; review the fields before using the estimate."
)
if st.button(
    "Use this sentence",
    icon=":material/arrow_forward:",
    key="extract_market_details",
):
    with st.spinner("Reading your market-sizing question..."):
        parsed = parse_question_locally(question)
    if _show_ai_result(parsed, "Review the extracted details below."):
        for field in ("sector", "geography", "customer_segment", "currency"):
            st.session_state[field] = parsed.get(field) or ""
        st.session_state["base_year"] = parsed.get("base_year") or sector_pack["base_year"]
        for key in (
            "number_of_target_customers",
            "adoption_rate_percent",
            "annual_spend_per_customer",
        ):
            st.session_state[key] = None
        for input_id in input_by_id:
            st.session_state[f"{input_id}_source_name"] = ""
            st.session_state[f"{input_id}_source_url"] = ""
            st.session_state[f"{input_id}_source_date"] = ""
            st.session_state[f"{input_id}_type"] = "Assumption"
            st.session_state[f"{input_id}_notes"] = ""
        missing_fields = [
            label
            for key, label in (
                ("sector", "industry"),
                ("geography", "geography"),
            )
            if not parsed.get(key)
        ]
        if missing_fields:
            st.warning(
                f"Couldn't identify the {', '.join(missing_fields)} from the sentence. "
                "Enter it in the fields below."
            )

scope_columns = st.columns(3)
scope_columns[0].text_input("Service industry / category", key="sector")
scope_columns[1].text_input("Geography", key="geography")
scope_columns[2].text_input("Customer segment", key="customer_segment")
year_columns = st.columns(2)
year_columns[0].number_input(
    "Base year",
    min_value=1900,
    max_value=2200,
    step=1,
    key="base_year",
)
year_columns[1].text_input("Currency code", key="currency", max_chars=8)

st.caption(
    f"{st.session_state['sector']} · {st.session_state['geography']} · "
    f"{st.session_state['customer_segment']} · {st.session_state['base_year']}"
)
if sector_pack.get("demo_note"):
    st.warning(sector_pack["demo_note"])

with st.container(border=True):
    st.subheader("What assumptions should we use?")
    st.caption(
        "To calculate annual TAM, provide these three inputs. Enter researched "
        "figures or your own clearly labeled assumptions; the tool will not "
        "invent market numbers."
    )
    assumption_columns = st.columns(3)
    customers = assumption_columns[0].number_input(
        "How many potential customers?",
        min_value=0,
        step=1,
        key="number_of_target_customers",
        placeholder="Enter customer count",
        help="Potential customers in the selected geography and segment.",
    )
    adoption_percent = assumption_columns[1].number_input(
        "What adoption rate should we assume (%)?",
        min_value=0.0,
        max_value=100.0,
        step=1.0,
        key="adoption_rate_percent",
        placeholder="Enter a percentage",
        help="The share of potential customers expected to buy this service.",
    )
    annual_spend = assumption_columns[2].number_input(
        f"What is annual spend per customer ({st.session_state['currency']})?",
        min_value=0.0,
        step=100.0,
        key="annual_spend_per_customer",
        placeholder="Enter annual spend",
        help="Average annual service spend for one adopting customer.",
    )

input_values = {
    "number_of_target_customers": customers,
    "adoption_rate": adoption_percent / 100 if adoption_percent is not None else None,
    "annual_spend_per_customer": annual_spend,
}

with st.sidebar:
    st.header("Evidence and controls", icon=":material/tune:")
    st.button(
        "Reset to example",
        icon=":material/restart_alt:",
        key="reset_to_example",
        on_click=_reset_to_example,
    )
    with st.expander("Sources and confidence", icon=":material/verified_user:"):
        st.caption(
            "Cite sourced estimates. For assumptions, explain the rationale in notes."
        )
        inputs = []
        for input_id, item in input_by_id.items():
            st.markdown(f"**{item['label']}**")
            confidence_type = st.selectbox(
                "Input classification",
                INPUT_TYPES,
                key=f"{input_id}_type",
            )
            if confidence_type == "Assumption":
                st.caption(
                    "No external citation is required, but explain the assumption below."
                )
            elif confidence_type == "AI estimate - unverified":
                st.caption("This suggestion must be independently checked before use.")
            source_name = st.text_input(
                "Source name",
                key=f"{input_id}_source_name",
            )
            source_url = st.text_input(
                "Source URL",
                key=f"{input_id}_source_url",
                placeholder="https://...",
            )
            source_date = st.text_input(
                "Source date",
                key=f"{input_id}_source_date",
                placeholder="YYYY-MM-DD",
            )
            notes = st.text_area(
                "Notes and assumptions",
                key=f"{input_id}_notes",
            )
            inputs.append(
                {
                    **item,
                    "value": input_values[input_id],
                    "source_name": source_name,
                    "source_url": source_url,
                    "source_date": source_date,
                    "type": confidence_type,
                    "notes": notes,
                }
            )

issue_rows = validate_inputs(inputs)
evidence_rows = [
    {
        "Input": item["label"],
        "Value": item["value"],
        "Unit": item["unit"],
        "Classification": item["type"],
        "Source": item["source_name"],
        "Source date": item["source_date"],
        "Source URL": item["source_url"],
        "Notes": item["notes"],
    }
    for item in inputs
]

st.subheader("Estimate overview")
if issue_rows:
    st.warning(
        f"{len(issue_rows)} evidence or classification issue(s) to review. "
        "Complete required source details and explain assumptions."
    )
else:
    st.success("Input classifications and evidence details look complete.")

if issue_rows:
    with st.expander("Review evidence gaps"):
        st.dataframe(
            pd.DataFrame(issue_rows),
            hide_index=True,
            width="stretch",
            alt="Missing source details and unverified estimates",
        )

if any(value is None for value in input_values.values()):
    with st.container(border=True):
        st.subheader("Answer the assumptions to calculate TAM")
        st.write(
            "Fill in all three questions above. Zero is allowed when it is an "
            "intentional value; blank inputs prevent a result from being shown."
        )
else:
    try:
        tam, steps = calculate_tam(inputs)
        tam_range = calculate_range(inputs, low_pct=0.10, high_pct=0.20)
        sensitivity_rows = sensitivity(inputs, pct=0.10)
    except ValueError as error:
        st.error(f"Cannot calculate TAM: {error}")
    else:
        currency = st.session_state["currency"] or "currency"
        metric_columns = st.columns(3, gap="medium")
        metric_columns[0].metric(
            "Base annual TAM",
            _format_currency(tam, currency),
            border=True,
        )
        metric_columns[1].metric(
            "Low scenario (-10%)",
            _format_currency(tam_range["low"], currency),
            border=True,
        )
        metric_columns[2].metric(
            "High scenario (+20%)",
            _format_currency(tam_range["high"], currency),
            border=True,
        )
        st.caption(
            "Low/base/high is an illustrative scenario range, not a statistical "
            "confidence interval."
        )

        sensitivity_frame = pd.DataFrame(sensitivity_rows)
        chart = go.Figure()
        chart.add_trace(
            go.Bar(
                name="10% lower",
                y=sensitivity_frame["label"],
                x=sensitivity_frame["impact_low"],
                orientation="h",
            )
        )
        chart.add_trace(
            go.Bar(
                name="10% higher",
                y=sensitivity_frame["label"],
                x=sensitivity_frame["impact_high"],
                orientation="h",
            )
        )
        chart.update_layout(
            barmode="group",
            title="How much each assumption moves TAM",
            xaxis_title=f"Change in TAM ({currency}/year)",
            yaxis_title=None,
            margin={"l": 8, "r": 8, "t": 16, "b": 8},
        )
        dashboard_columns = st.columns([1.6, 1], gap="medium")
        with dashboard_columns[0]:
            with st.container(border=True):
                st.subheader("Sensitivity")
                st.plotly_chart(
                    chart,
                    width="stretch",
                    alt="TAM impact when each input changes by ten percent",
                )
        with dashboard_columns[1]:
            with st.container(border=True):
                st.subheader("Method")
                st.caption(sector_pack["method"].replace("-", " ").title())
                st.code(sector_pack["formula"], language="text")
                st.caption(
                    "Target customers × adoption rate × annual spend per customer"
                )

        with st.expander("Calculation steps"):
            st.dataframe(
                pd.DataFrame(steps),
                hide_index=True,
                width="stretch",
                alt="Reproducible TAM calculation steps and units",
            )

with st.expander("Input sources and assumptions"):
    st.dataframe(
        pd.DataFrame(evidence_rows),
        hide_index=True,
        width="stretch",
        alt="Input values, classifications, source links, dates, and notes",
    )

with st.expander("AI research support", icon=":material/auto_awesome:"):
    st.caption(
        "AI suggestions are unverified. Confirm every figure and source before "
        "using it; all arithmetic stays in Python."
    )
    if st.button("Suggest sizing drivers", icon=":material/lightbulb:"):
        with st.spinner("Generating unverified research suggestions..."):
            suggestions = suggest_drivers(
                st.session_state["sector"],
                st.session_state["geography"],
                st.session_state["customer_segment"],
                int(st.session_state["base_year"]),
            )
        if _show_ai_result(
            suggestions,
            "Suggestions are unverified; verify them before use.",
        ):
            st.markdown(f"**Recommended method:** {suggestions['recommended_method']}")
            st.markdown(f"**Formula:** {suggestions['formula']}")
            st.dataframe(
                pd.DataFrame(suggestions["inputs"]),
                hide_index=True,
                width="stretch",
                alt="AI-generated unverified driver suggestions",
            )

    if not any(value is None for value in input_values.values()):
        if st.button("Explain this result", icon=":material/description:"):
            with st.spinner("Writing an explanation..."):
                explanation = explain_result(
                    {
                        "tam": tam,
                        "currency": currency,
                        "range": tam_range,
                        "base_year": st.session_state["base_year"],
                    },
                    inputs,
                )
            if "error" in explanation:
                st.error(explanation["error"])
            else:
                st.markdown(explanation["explanation"])
                st.caption(f"AI model used: {explanation['model_used']}")
