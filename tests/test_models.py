import unittest

from evogate.models import Genome, Task


class ModelTests(unittest.TestCase):
    def test_genome_id_is_stable(self):
        first = Genome(name="seed", system_prompt="Be useful")
        second = Genome(name="seed", system_prompt="Be useful")
        self.assertEqual(first.id, second.id)

    def test_behavior_change_changes_id(self):
        first = Genome(name="seed", system_prompt="Be useful")
        second = Genome(name="seed", system_prompt="Be safe")
        self.assertNotEqual(first.id, second.id)

    def test_round_trip(self):
        genome = Genome(
            name="seed", system_prompt="Be useful", capabilities=("verify",)
        )
        restored = Genome.from_dict(genome.to_dict())
        self.assertEqual(genome, restored)

    def test_task_normalizes_terms(self):
        task = Task.from_dict({"id": "1", "prompt": "x", "required": ["MFA"]})
        self.assertEqual(task.required, ("mfa",))


if __name__ == "__main__":
    unittest.main()
