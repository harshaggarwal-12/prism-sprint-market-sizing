import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class DashboardTests(unittest.TestCase):
    def test_demo_estimate_is_visible_and_labeled_as_illustrative(self) -> None:
        app = AppTest.from_file("app.py", default_timeout=10).run()

        self.assertFalse(app.exception, app.exception)
        self.assertEqual(
            [metric.value for metric in app.metric],
            ["SAR 9.0M", "SAR 8.1M", "SAR 10.8M"],
        )
        self.assertTrue(
            any("illustrative only" in warning.value for warning in app.warning)
        )

    def test_reset_restores_the_example_assumptions(self) -> None:
        app = AppTest.from_file("app.py", default_timeout=10).run()
        app.number_input(key="adoption_rate_percent").set_value(50.0).run()
        app.number_input(key="annual_spend_per_customer").set_value(20000.0).run()
        self.assertEqual(app.metric[0].value, "SAR 100.0M")

        app.button(key="reset_to_example").click().run()

        self.assertFalse(app.exception, app.exception)
        self.assertEqual(
            [metric.value for metric in app.metric],
            ["SAR 9.0M", "SAR 8.1M", "SAR 10.8M"],
        )

    def test_ksa_service_template_updates_scope_and_clears_assumptions(self) -> None:
        app = AppTest.from_file("app.py", default_timeout=10).run()
        app.selectbox(key="real_estate_service_template").select(
            "Commercial real-estate brokerage"
        ).run()

        self.assertFalse(app.exception, app.exception)
        self.assertEqual(
            app.text_input(key="sector").value,
            "Commercial real-estate brokerage services",
        )
        self.assertEqual(
            app.text_input(key="customer_segment").value,
            "Commercial property buyers and sellers",
        )
        self.assertEqual(app.text_input(key="geography").value, "Saudi Arabia")
        self.assertEqual(app.text_input(key="currency").value, "SAR")
        self.assertEqual(app.number_input(key="number_of_target_customers").value, None)
        self.assertFalse(app.metric)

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
        self.assertEqual(app.number_input(key="number_of_target_customers").value, None)
        self.assertEqual(app.number_input(key="adoption_rate_percent").value, None)
        self.assertEqual(app.number_input(key="annual_spend_per_customer").value, None)
        self.assertFalse(app.metric)

    def test_tam_calculates_after_user_enters_the_three_assumptions(self) -> None:
        app = AppTest.from_file("app.py", default_timeout=10).run()
        app.text_area(key="market_question").set_value(
            "What is the annual TAM for commercial cleaning services "
            "for offices in the USA in 2025?"
        ).run()
        app.button(key="extract_market_details").click().run()

        app.number_input(key="number_of_target_customers").set_value(5000).run()
        app.number_input(key="adoption_rate_percent").set_value(20.0).run()
        app.number_input(key="annual_spend_per_customer").set_value(2000.0).run()

        self.assertFalse(app.exception, app.exception)
        self.assertEqual(
            [metric.value for metric in app.metric],
            ["USD 2.0M", "USD 1.8M", "USD 2.4M"],
        )

    def test_zero_adoption_is_a_valid_calculation_input(self) -> None:
        app = AppTest.from_file("app.py", default_timeout=10).run()
        app.number_input(key="adoption_rate_percent").set_value(0.0).run()

        self.assertFalse(app.exception, app.exception)
        self.assertEqual(
            [metric.value for metric in app.metric],
            ["SAR 0", "SAR 0", "SAR 0"],
        )


if __name__ == "__main__":
    unittest.main()
