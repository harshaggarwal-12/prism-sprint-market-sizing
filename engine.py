"""Deterministic TAM calculations. AI is not used for arithmetic."""

import json
import math
from pathlib import Path
from typing import Any


REQUIRED_INPUT_IDS = (
    "number_of_target_customers",
    "adoption_rate",
    "annual_spend_per_customer",
)


def load_sector(path: str | Path) -> dict[str, Any]:
    """Load a sector pack from a JSON file."""
    with Path(path).open(encoding="utf-8") as sector_file:
        sector = json.load(sector_file)
    if not isinstance(sector, dict) or not isinstance(sector.get("inputs"), list):
        raise ValueError("Sector pack must be a JSON object with an inputs list.")
    return sector


def validate_inputs(inputs: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Return source-completeness and uncertainty flags for each input."""
    issues: list[dict[str, str]] = []
    for item in inputs:
        input_id = str(item.get("id", "unknown"))
        for field in ("value",):
            value = item.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                issues.append(
                    {
                        "input_id": input_id,
                        "field": field,
                        "issue": f"Missing {field}.",
                    }
                )
        input_type = item.get("type")
        if input_type in ("Sourced", "Estimate"):
            for field in ("source_name", "source_url", "source_date"):
                value = item.get(field)
                if value is None or (isinstance(value, str) and not value.strip()):
                    issues.append(
                        {
                            "input_id": input_id,
                            "field": field,
                            "issue": f"Missing {field} for a {input_type.lower()} input.",
                        }
                    )
        elif input_type == "Assumption":
            notes = item.get("notes")
            if notes is None or (isinstance(notes, str) and not notes.strip()):
                issues.append(
                    {
                        "input_id": input_id,
                        "field": "notes",
                        "issue": "Explain the basis for this assumption.",
                    }
                )
        elif input_type == "AI estimate - unverified":
            issues.append(
                {
                    "input_id": input_id,
                    "field": "type",
                    "issue": "Uncertain: AI estimate has not been verified.",
                }
            )
        else:
            issues.append(
                {
                    "input_id": input_id,
                    "field": "type",
                    "issue": "Missing or invalid input classification.",
                }
            )
    return issues


def _read_numeric_inputs(inputs: list[dict[str, Any]]) -> dict[str, float]:
    by_id = {item.get("id"): item for item in inputs}
    missing = [input_id for input_id in REQUIRED_INPUT_IDS if input_id not in by_id]
    if missing:
        raise ValueError(f"Missing required inputs: {', '.join(missing)}.")

    values: dict[str, float] = {}
    for input_id in REQUIRED_INPUT_IDS:
        raw_value = by_id[input_id].get("value")
        if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float)):
            raise ValueError(f"Input '{input_id}' must have a numeric value.")
        value = float(raw_value)
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"Input '{input_id}' must be a finite, non-negative number.")
        values[input_id] = value
    if values["adoption_rate"] > 1:
        raise ValueError("Input 'adoption_rate' must be a fraction between 0 and 1.")
    return values


def calculate_tam(
    inputs: list[dict[str, Any]],
) -> tuple[float, list[dict[str, Any]]]:
    """Calculate TAM and return its arithmetic as a step table."""
    values = _read_numeric_inputs(inputs)
    customers = values["number_of_target_customers"]
    adoption_rate = values["adoption_rate"]
    annual_spend = values["annual_spend_per_customer"]
    adopted_customers = customers * adoption_rate
    total = adopted_customers * annual_spend

    steps = [
        {
            "step": "Target customers",
            "formula": "number_of_target_customers",
            "value": customers,
            "unit": "customers",
        },
        {
            "step": "Adopting customers",
            "formula": "target customers * adoption rate",
            "value": adopted_customers,
            "unit": "customers",
        },
        {
            "step": "Total addressable market",
            "formula": "adopting customers * annual spend per customer",
            "value": total,
            "unit": "currency/year",
        },
    ]
    return total, steps


def calculate_range(
    inputs: list[dict[str, Any]], low_pct: float, high_pct: float
) -> dict[str, float]:
    """Calculate TAM using downside/upside percentage adjustments to the base."""
    for name, percentage in (("low_pct", low_pct), ("high_pct", high_pct)):
        if (
            isinstance(percentage, bool)
            or not isinstance(percentage, (int, float))
            or not math.isfinite(percentage)
            or percentage < 0
        ):
            raise ValueError(f"{name} must be a finite, non-negative fraction.")
    if low_pct > 1:
        raise ValueError("low_pct cannot exceed 1 (100%).")

    base, _ = calculate_tam(inputs)
    return {
        "low": base * (1 - low_pct),
        "base": base,
        "high": base * (1 + high_pct),
    }


def sensitivity(inputs: list[dict[str, Any]], pct: float) -> list[dict[str, Any]]:
    """Return one-at-a-time TAM impacts for a relative +/-pct change per input."""
    if (
        isinstance(pct, bool)
        or not isinstance(pct, (int, float))
        or not math.isfinite(pct)
        or pct < 0
        or pct > 1
    ):
        raise ValueError("pct must be a finite fraction between 0 and 1.")

    base, _ = calculate_tam(inputs)
    by_id = {item.get("id"): item for item in inputs}
    results: list[dict[str, Any]] = []
    for input_id in REQUIRED_INPUT_IDS:
        original = by_id[input_id]["value"]
        low_value = original * (1 - pct)
        high_value = original * (1 + pct)
        if input_id == "adoption_rate":
            high_value = min(high_value, 1)

        low_inputs = [dict(item) for item in inputs]
        high_inputs = [dict(item) for item in inputs]
        next(item for item in low_inputs if item.get("id") == input_id)["value"] = low_value
        next(item for item in high_inputs if item.get("id") == input_id)["value"] = high_value
        low_tam, _ = calculate_tam(low_inputs)
        high_tam, _ = calculate_tam(high_inputs)
        results.append(
            {
                "input_id": input_id,
                "label": by_id[input_id].get("label", input_id),
                "base_tam": base,
                "low_tam": low_tam,
                "high_tam": high_tam,
                "impact_low": low_tam - base,
                "impact_high": high_tam - base,
            }
        )
    return sorted(
        results,
        key=lambda row: max(abs(row["impact_low"]), abs(row["impact_high"])),
        reverse=True,
    )
