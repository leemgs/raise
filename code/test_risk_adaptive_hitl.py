import unittest

from risk_adaptive_hitl import (
    ACTIONS,
    Claim,
    estimated_error_probability,
    route_confidence_budget,
    route_risk_adaptive,
    tune_human_weight,
)


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.claims = [
            Claim(0, 0.95, 0.95, 0.1, 0.1, 0.1, False, False),
            Claim(1, 0.90, 0.10, 0.9, 0.8, 0.8, True, True),
            Claim(2, 0.30, 0.90, 0.1, 0.1, 0.1, False, False),
        ]

    def test_risk_reflects_more_than_confidence(self):
        self.assertGreater(
            estimated_error_probability(self.claims[1]),
            estimated_error_probability(self.claims[2]),
        )

    def test_confidence_baseline_obeys_budget(self):
        routes = route_confidence_budget(self.claims, 1)
        self.assertEqual(sum(a.name != "auto" for a in routes.values()), 1)
        self.assertNotEqual(routes[2].name, "auto")

    def test_adaptive_router_returns_all_claims(self):
        routes = route_risk_adaptive(self.claims, human_weight=0.02)
        self.assertEqual(set(routes), {0, 1, 2})
        self.assertNotEqual(routes[1].name, "auto")

    def test_multiplier_respects_target_with_discrete_tolerance(self):
        claims = self.claims * 10
        claims = [
            Claim(
                i,
                claim.confidence,
                claim.support,
                claim.impact,
                claim.novelty,
                claim.disagreement,
                claim.policy_sensitive,
                claim.error,
            )
            for i, claim in enumerate(claims)
        ]
        weight = tune_human_weight(claims, 10)
        reviewed = sum(
            action.name != ACTIONS[0].name
            for action in route_risk_adaptive(claims, weight).values()
        )
        self.assertLessEqual(reviewed, 10)


if __name__ == "__main__":
    unittest.main()
