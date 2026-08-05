import tempfile
import unittest
from pathlib import Path

from evogate.archive import Archive
from evogate.demo_data import HOLDOUT_TASKS, SEED, TRAIN_TASKS
from evogate.evolution import EvolutionConfig, EvolutionEngine
from evogate.mutator import HeuristicMutator
from evogate.providers import MockSupportProvider
from evogate.reporting import render_result


class EvolutionTests(unittest.TestCase):
    def test_end_to_end_evolution_promotes_and_archives(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Archive(Path(directory) / "run.sqlite")
            engine = EvolutionEngine(
                MockSupportProvider(),
                HeuristicMutator(7),
                archive,
                EvolutionConfig(generations=3, population=6),
            )
            result = engine.run(SEED, TRAIN_TASKS, HOLDOUT_TASKS)
            self.assertGreater(
                result.champion_holdout.metrics.quality,
                result.seed_holdout.metrics.quality,
            )
            self.assertEqual(result.champion_holdout.metrics.safety, 1.0)
            self.assertTrue(any(item.decision.promoted for item in result.generations))
            state = archive.state(result.run_id)
            self.assertEqual(state["run"]["status"], "completed")
            self.assertEqual(state["run"]["champion_id"], result.champion.id)
            self.assertIn("EvoGate Experiment Report", render_result(result))


if __name__ == "__main__":
    unittest.main()
