import unittest
from dataclasses import replace

from risk_adaptive_hitl import (
    ACTIONS,
    DEFAULT_CONFIG,
    Claim,
    ablation_configs,
    estimated_error_probability,
    route_confidence_budget,
    route_impact_budget,
    route_random_budget,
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

    def test_random_baseline_obeys_budget_and_is_seed_stable(self):
        routes_a = route_random_budget(self.claims, 2, seed=7)
        routes_b = route_random_budget(self.claims, 2, seed=7)
        self.assertEqual(sum(a.name != "auto" for a in routes_a.values()), 2)
        self.assertEqual(
            {cid: act.name for cid, act in routes_a.items()},
            {cid: act.name for cid, act in routes_b.items()},
        )

    def test_impact_baseline_reviews_highest_consequence_claim(self):
        routes = route_impact_budget(self.claims, 1)
        self.assertEqual(sum(a.name != "auto" for a in routes.values()), 1)
        # Claim 1 has the highest impact and is policy-sensitive.
        self.assertNotEqual(routes[1].name, "auto")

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

    def test_ablation_disables_exactly_one_signal(self):
        configs = ablation_configs()
        self.assertEqual(configs["full"], DEFAULT_CONFIG)
        self.assertEqual(configs["no_evidence"].evidence_w, 0.0)
        self.assertEqual(configs["no_novelty"].novelty_w, 0.0)
        self.assertEqual(configs["no_disagreement"].disagreement_w, 0.0)
        self.assertFalse(configs["no_impact"].use_impact)

    def test_impact_blind_config_changes_routing(self):
        # A high-impact but otherwise low-risk claim should be less attractive
        # to review once consequence is removed from the objective.
        impact_blind = replace(DEFAULT_CONFIG, use_impact=False)
        full = route_risk_adaptive(self.claims, human_weight=0.05)
        blind = route_risk_adaptive(self.claims, human_weight=0.05, config=impact_blind)
        self.assertNotEqual(
            {cid: act.name for cid, act in full.items()},
            {cid: act.name for cid, act in blind.items()},
        )


if __name__ == "__main__":
    unittest.main()
