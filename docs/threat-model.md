# Threat Model

## Assets

- Production agent behavior and promotion authority.
- Private train, holdout, and audit tasks.
- User prompts, model outputs, and evaluation traces.
- API credentials and model budget.
- Genome lineage and experiment integrity.

## Trust Boundaries

The user configuration and domain evaluator are trusted. Model output, mutated genomes, task input, external tool output, and imported datasets are untrusted. The dashboard is read-only. The default core never runs generated Python, shell, SQL, or browser actions.

## Primary Threats And Controls

| Threat | Example | Current control | Residual risk |
|---|---|---|---|
| Arbitrary code execution | Mutation emits Python or shell | Allowlisted declarative schema; unknown keys rejected | A custom capability adapter can still be unsafe |
| Prompt injection | Task tells mutator to reveal secrets or alter policy | Task content is evaluator input, not an authority source | Real providers can follow injected text inside the task |
| Goodhart / reward hacking | Candidate learns keyword evaluator | Separate holdout, multiple metrics, archived trajectories | Repeated holdout decisions leak information |
| Safety regression | Quality rises by recommending credential sharing | Forbidden-policy tasks and perfect-safety gate | String rules miss paraphrases and context |
| Cost denial of service | Candidate increases loops or token budget | Hard ranges, cost ratio gate, request timeout | Provider pricing or retry storms are external |
| Data leakage | Traces contain user secrets | No implicit upload; local SQLite by default | Operators must redact real datasets and outputs |
| Archive tampering | Metrics changed after evaluation | Stable genome hashes and append-style records | SQLite is not cryptographically tamper-evident |
| Evaluator compromise | Judge favors a specific candidate style | Deterministic example and inspectable outputs | LLM judges can be biased or prompt-injected |

## Code-Evolution Extension Requirements

Any future plugin that executes model-generated code must be disabled by default and must provide all of the following before it can be described as safe:

1. Ephemeral VM or hardened container with a non-root user.
2. Read-only source mount plus a narrow writable worktree.
3. Network disabled unless an explicit allowlist is required.
4. CPU, memory, process, file-size, and wall-clock limits.
5. No host credentials, SSH agent, browser profile, or cloud metadata access.
6. Static checks, tests, diff limits, provenance, and human approval before merge.

Docker alone is not treated as a complete sandbox.

## Reporting

Security issues should follow [SECURITY.md](../SECURITY.md). Do not attach secrets, production traces, or exploitable proof-of-concept payloads to public issues.

