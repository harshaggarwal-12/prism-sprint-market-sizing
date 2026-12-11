import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class DashboardTests(unittest.TestCase):
    def test_demo_estimate_is_visible_and_labeled_as_illustrative(self) -> None:
        app = AppTest.from_file("app.py", default_timeout=10).run()

        self.assertFalse(app.exception, app.exception)
        self.assertEqual(
            [metric.value for metric in app.metric],
            ["USD 30.0M", "USD 27.0M", "USD 36.0M"],
        )
        self.assertTrue(
            any("illustrative assumptions only" in warning.value for warning in app.warning)
        )

    def test_reset_restores_the_example_assumptions(self) -> None:
        app = AppTest.from_file("app.py", default_timeout=10).run()
        app.number_input(key="adoption_rate_percent").set_value(50.0).run()
        app.number_input(key="annual_spend_per_customer").set_value(20000.0).run()
        self.assertEqual(app.metric[0].value, "USD 100.0M")

        app.button(key="reset_to_example").click().run()

        self.assertFalse(app.exception, app.exception)
        self.assertEqual(
            [metric.value for metric in app.metric],
            ["USD 30.0M", "USD 27.0M", "USD 36.0M"],
        )

    @patch.dict("os.environ", {"GEMINI_API_KEY": ""})
    def test_sentence_populates_editable_market_scope_without_api_key(self) -> None:
        app = AppTest.from_file("app.py", default_timeout=10).run()
        app.text_area(key="market_question").set_value(
            "What is the annual TAM for commercial cleaning services "
            "for offices in the USA in 2025?"
        ).run()
        app.button(key="extract_market_details").click().run()

        self.assertFalse(app.exception, app.exception)
        self.assertEqual(
            app.text_input(key="sector").value,
            "commercial cleaning services",
        )
        self.assertEqual(app.text_input(key="geography").value, "USA")
        self.assertEqual(app.text_input(key="customer_segment").value, "Offices")
        self.assertEqual(app.number_input(key="base_year").value, 2025)
        self.assertEqual(app.text_input(key="currency").value, "USD")


if __name__ == "__main__":
    unittest.main()
