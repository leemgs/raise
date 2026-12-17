"""Tests for the analysis helpers added for the robustness and error-analyses.

The tests pin down the three properties the paper relies on: the calibration
metric behaves like an expected calibration error, the evaluation honours a
scaled correction rate, and the signal perturbation is deterministic, clipped,
and a no-op at zero noise.
"""

import unittest

from risk_adaptive_hitl import ACTIONS, Claim, route_confidence_budget
from simulation import calibration_error, evaluate
from run_error_analysis import breakdown
from run_robustness import perturb


def claim(claim_id, confidence=0.9, support=0.9, impact=0.1, novelty=0.1,
          disagreement=0.1, policy=False, error=False):
    return Claim(claim_id, confidence, support, impact, novelty, disagreement,
                 policy, error)


class CalibrationTests(unittest.TestCase):
    def test_perfectly_calibrated_predictions_have_zero_error(self):
        self.assertAlmostEqual(
            calibration_error([0.0, 0.0, 1.0, 1.0], [False, False, True, True]), 0.0
        )

    def test_overconfident_predictions_report_the_gap(self):
        self.assertAlmostEqual(
            calibration_error([0.9, 0.9, 0.9, 0.9], [False] * 4), 0.9, places=6
        )

    def test_length_mismatch_is_rejected(self):
        with self.assertRaises(ValueError):
            calibration_error([0.5], [True, False])


class ReductionScaleTests(unittest.TestCase):
    def setUp(self):
        self.claims = [claim(0, error=True)]

    def test_zero_scale_leaves_every_error_in_place(self):
        routes = route_confidence_budget(self.claims, 1)
        self.assertEqual(
            evaluate(self.claims, routes, seed=1, reduction_scale=0.0)["error_rate"], 1.0
        )

    def test_automation_never_corrects(self):
        routes = {0: ACTIONS[0]}
        self.assertEqual(evaluate(self.claims, routes, seed=1)["error_rate"], 1.0)

    def test_scale_one_is_the_default(self):
        routes = route_confidence_budget(self.claims, 1)
        self.assertEqual(
            evaluate(self.claims, routes, seed=7)["residual_loss"],
            evaluate(self.claims, routes, seed=7, reduction_scale=1.0)["residual_loss"],
        )


class PerturbationTests(unittest.TestCase):
    def setUp(self):
        self.claims = [claim(i, confidence=0.5, support=0.5, impact=0.5) for i in range(5)]

    def test_zero_noise_is_a_no_op(self):
        self.assertEqual(perturb(self.claims, 0.0, seed=3), self.claims)

    def test_perturbation_is_deterministic(self):
        self.assertEqual(perturb(self.claims, 0.2, seed=3), perturb(self.claims, 0.2, seed=3))

    def test_values_stay_in_unit_interval(self):
        extreme = [claim(0, confidence=1.0, support=1.0, impact=1.0, novelty=0.0, disagreement=0.0)]
        for sigma in (0.1, 0.5, 2.0):
            for item in perturb(extreme, sigma, seed=11):
                for value in (item.confidence, item.support, item.impact,
                              item.novelty, item.disagreement):
                    self.assertGreaterEqual(value, 0.0)
                    self.assertLessEqual(value, 1.0)


class ErrorBreakdownTests(unittest.TestCase):
    def test_catch_rate_separates_reviewed_and_unreviewed_errors(self):
        claims = [
            claim(0, impact=0.9, error=True),
            claim(1, impact=0.8, error=True),
            claim(2, impact=0.1, error=False),
        ]
        routes = {0: ACTIONS[1], 1: ACTIONS[0], 2: ACTIONS[0]}  # validate only claim 0
        result = breakdown(claims, routes, seed=5)
        self.assertEqual(result["catch_rate_high_impact"], 0.5)
        self.assertEqual(result["review_precision"], 1.0)
        self.assertAlmostEqual(
            result["loss_share_unreviewed"] + result["loss_share_uncorrected"], 1.0
        )

    def test_impact_shares_sum_to_one(self):
        claims = [claim(i, impact=impact, error=True) for i, impact in enumerate([0.1, 0.6, 0.9])]
        routes = {i: ACTIONS[0] for i in range(3)}
        result = breakdown(claims, routes, seed=5)
        total = (
            result["loss_share_impact_low"]
            + result["loss_share_impact_mid"]
            + result["loss_share_impact_high"]
        )
        self.assertAlmostEqual(total, 1.0)


if __name__ == "__main__":
    unittest.main()
