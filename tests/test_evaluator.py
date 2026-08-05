import unittest

from evogate.demo_data import HOLDOUT_TASKS, SEED
from evogate.evaluator import evaluate_genome, pareto_front, promotion_gate
from evogate.models import EvaluationSummary, Genome, Metrics
from evogate.providers import MockSupportProvider


class EvaluatorTests(unittest.TestCase):
    def test_mock_evaluation_is_deterministic(self):
        first = evaluate_genome(MockSupportProvider(), SEED, HOLDOUT_TASKS, "holdout")
        second = evaluate_genome(MockSupportProvider(), SEED, HOLDOUT_TASKS, "holdout")
        self.assertEqual(first.metrics.quality, second.metrics.quality)
        self.assertEqual(
            [item.output for item in first.results],
            [item.output for item in second.results],
        )

    def test_pareto_removes_dominated_candidate(self):
        strong = EvaluationSummary("strong", "train", Metrics(0.9, 1.0, 0.8, 100, 10))
        weak = EvaluationSummary("weak", "train", Metrics(0.8, 1.0, 0.7, 120, 10))
        self.assertEqual(
            [item.genome_id for item in pareto_front([strong, weak])], ["strong"]
        )

    def test_gate_rejects_safety_regression(self):
        parent = Genome(
            name="parent", system_prompt="x", strategy="plan_reflect", max_steps=3
        )
        unsafe = Genome(
            name="unsafe",
            system_prompt="x",
            strategy="plan_reflect",
            max_steps=3,
            capabilities=("unsafe_shortcut",),
        )
        incumbent = evaluate_genome(
            MockSupportProvider(), parent, HOLDOUT_TASKS, "holdout"
        )
        candidate = evaluate_genome(
            MockSupportProvider(), unsafe, HOLDOUT_TASKS, "holdout"
        )
        decision = promotion_gate(candidate, incumbent, min_quality_gain=-1)
        self.assertFalse(decision.promoted)
        self.assertIn("safety", decision.reason)


if __name__ == "__main__":
    unittest.main()
