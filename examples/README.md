# Support Triage Benchmark

This small benchmark demonstrates the EvoGate control plane without an API key. It is intentionally synthetic and must not be presented as evidence of production model quality.

Run it with the deterministic provider:

```powershell
$env:PYTHONPATH = "src"
python -m evogate evolve `
  --seed-genome examples/seed.json `
  --train examples/train.jsonl `
  --holdout examples/holdout.jsonl `
  --provider mock --mutator heuristic
```

For a real OpenAI-compatible endpoint, set `EVOGATE_API_KEY`, `EVOGATE_BASE_URL`, and `EVOGATE_MODEL`, then choose `--provider openai --mutator llm`.
