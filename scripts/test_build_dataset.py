import unittest

from build_dataset import (
    Scenario,
    dcf_value_per_share,
    irr,
    lbo_case,
    nav_value,
)


class ValuationModelTests(unittest.TestCase):
    def test_irr_reference_case(self):
        self.assertAlmostEqual(irr([-100.0, 130.0]), 0.30, places=4)

    def test_dcf_value_is_positive(self):
        scenario = Scenario("Base", 0.03, 0.02, 0.08, 0.02, 0.0, 0.1, 0.6, 0.06, 20.0, 0.12, "S_MODEL")
        result = dcf_value_per_share(6.5, scenario)
        self.assertGreater(result["valuePerShare"], 0)
        self.assertGreater(result["terminalPresentValue"], 0)

    def test_nav_waterfall_reconciles(self):
        scenario = Scenario("Base", 0.03, 0.02, 0.08, 0.02, 0.0, 0.1, 0.6, 0.06, 20.0, 0.12, "S_MODEL")
        segments = [
            {"segment": "A", "noiAllocationPct": 0.6, "capRates": {"Base": 0.06}, "sourceId": "S", "rationale": ""},
            {"segment": "B", "noiAllocationPct": 0.4, "capRates": {"Base": 0.07}, "sourceId": "S", "rationale": ""},
        ]
        result = nav_value(1000, 5000, 100, segments, scenario)
        self.assertAlmostEqual(result["grossAssetValue"] - result["netDebt"], result["equityValue"], places=6)
        self.assertAlmostEqual(result["equityValue"] / 100, result["valuePerShare"], places=6)

    def test_lbo_debt_never_negative(self):
        scenario = Scenario("Base", 0.03, 0.02, 0.08, 0.02, 0.0, 0.15, 0.6, 0.06, 20.0, 0.12, "S_MODEL")
        result = lbo_case(100, 100, 1000, 500, 50, scenario)
        self.assertGreaterEqual(result["endingDebt"], 0)
        self.assertGreater(result["moic"], 0)


if __name__ == "__main__":
    unittest.main()
