# Contributing

Create a focused issue before a large change. Pull requests should include tests, explain which Genome fields can change, document evaluator limitations, and provide dataset provenance. Run:

```bash
python -m pip install -e .[dev]
ruff format --check src tests
ruff check src tests
python -m unittest discover -s tests -v
python -m compileall -q src
```

Never commit credentials, private traces, hidden holdout tasks, or user data. Report quality, safety, cost, uncertainty, and failure cases together.
