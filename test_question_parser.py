import unittest
from unittest.mock import patch

from ai_helper import parse_question, parse_question_locally


class LocalQuestionParserTests(unittest.TestCase):
    def test_extracts_industry_segment_geography_year_and_currency(self) -> None:
        result = parse_question_locally(
            "What is the annual TAM for commercial cleaning services "
            "for offices in the USA in 2025?"
        )

        self.assertEqual(result["sector"], "commercial cleaning services")
        self.assertEqual(result["customer_segment"], "Offices")
        self.assertEqual(result["geography"], "USA")
        self.assertEqual(result["base_year"], 2025)
        self.assertEqual(result["currency"], "USD")

    def test_extracts_industry_and_uses_geography_currency_when_omitted(self) -> None:
        result = parse_question_locally(
            "Estimate TAM for outsourced tea products in India"
        )

        self.assertEqual(result["sector"], "outsourced tea products")
        self.assertEqual(result["geography"], "India")
        self.assertEqual(result["currency"], "INR")
        self.assertIsNone(result["base_year"])

    def test_extracts_ksa_alias_and_saudi_riyal(self) -> None:
        result = parse_question_locally(
            "Estimate TAM for residential property management services "
            "for landlords in KSA in 2025"
        )

        self.assertEqual(
            result["sector"],
            "residential property management services",
        )
        self.assertEqual(result["customer_segment"], "Landlords")
        self.assertEqual(result["geography"], "Saudi Arabia")
        self.assertEqual(result["currency"], "SAR")
        self.assertEqual(result["base_year"], 2025)

    @patch("ai_helper.os.getenv", return_value=None)
    def test_parse_question_works_without_an_api_key(self, _getenv) -> None:
        result = parse_question(
            "What is the annual TAM for office cleaning in Canada in 2026?"
        )

        self.assertNotIn("error", result)
        self.assertEqual(result["sector"], "office cleaning")
        self.assertEqual(result["geography"], "Canada")
        self.assertEqual(result["base_year"], 2026)
        self.assertEqual(result["method_used"], "Local rule-based extraction")


if __name__ == "__main__":
    unittest.main()
