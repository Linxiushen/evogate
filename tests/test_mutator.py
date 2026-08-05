import json
import unittest

from evogate.demo_data import SEED, TRAIN_TASKS
from evogate.evaluator import evaluate_genome
from evogate.models import ModelResponse
from evogate.mutator import HeuristicMutator, LLMSchemaMutator
from evogate.providers import MockSupportProvider, Provider


class StaticMutationProvider(Provider):
    def generate(self, task, genome):
        return ModelResponse("", 1, 1, 1)

    def complete(self, system_prompt, user_prompt, temperature=0.2):
        patch = [{"strategy": "reflect", "max_steps": 2, "capabilities": ["verify"]}]
        return ModelResponse(json.dumps(patch), 10, 10, 1)


class MutatorTests(unittest.TestCase):
    def test_heuristic_candidates_keep_lineage(self):
        feedback = evaluate_genome(MockSupportProvider(), SEED, TRAIN_TASKS, "train")
        candidates = HeuristicMutator(3).mutate(SEED, 4, 1, feedback)
        self.assertEqual(len(candidates), 4)
        self.assertTrue(all(candidate.parent_id == SEED.id for candidate in candidates))
        self.assertTrue(all(candidate.generation == 1 for candidate in candidates))

    def test_llm_mutation_is_schema_limited(self):
        feedback = evaluate_genome(MockSupportProvider(), SEED, TRAIN_TASKS, "train")
        candidate = LLMSchemaMutator(StaticMutationProvider()).mutate(
            SEED, 1, 1, feedback
        )[0]
        self.assertEqual(candidate.strategy, "reflect")
        self.assertEqual(candidate.capabilities, ("verify",))


if __name__ == "__main__":
    unittest.main()
