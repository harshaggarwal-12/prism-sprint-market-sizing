"""Smoke test for the deterministic engine and Gemini connection."""

from pprint import pprint
from pathlib import Path
import unittest

from ai_helper import parse_question
from engine import (
    calculate_range,
    calculate_tam,
    load_sector,
    sensitivity,
    validate_inputs,
)


class ValidateInputsTests(unittest.TestCase):
    def test_assumptions_need_rationale_but_not_source_citations(self) -> None:
        item = {
            "id": "adoption_rate",
            "value": 0.25,
            "type": "Assumption",
            "source_name": "",
            "source_url": "",
            "source_date": "",
            "notes": "Illustrative demo assumption.",
        }

        self.assertEqual(validate_inputs([item]), [])

    def test_sourced_inputs_require_name_url_and_date(self) -> None:
        item = {
            "id": "number_of_target_customers",
            "value": 100,
            "type": "Sourced",
            "source_name": "",
            "source_url": "",
            "source_date": "",
        }

        issues = validate_inputs([item])

        self.assertEqual(
            {issue["field"] for issue in issues},
            {"source_name", "source_url", "source_date"},
        )

    def test_assumption_without_notes_is_flagged(self) -> None:
        item = {
            "id": "annual_spend_per_customer",
            "value": 1000,
            "type": "Assumption",
            "notes": "",
        }

        issues = validate_inputs([item])

        self.assertEqual([issue["field"] for issue in issues], ["notes"])


def main() -> None:
    sector_path = Path(__file__).parent / "data" / "sectors" / "sample_sector.json"
    sector = load_sector(sector_path)
    inputs = sector["inputs"]

    print("Input validation flags:")
    pprint(validate_inputs(inputs))

    tam, steps = calculate_tam(inputs)
    print("\nCalculation table:")
    pprint(steps)
    print(f"\nTAM: {tam:,.2f} {sector['currency']}/year")
    print("Range (10% downside, 20% upside):")
    pprint(calculate_range(inputs, low_pct=0.10, high_pct=0.20))
    print("Sensitivity (10% change in each input):")
    pprint(sensitivity(inputs, pct=0.10))

    print("\nParsed question:")
    pprint(
        parse_question(
            "What is the annual TAM for commercial cleaning services for offices "
            "in the USA in 2025?"
        )
    )


if __name__ == "__main__":
    main()
