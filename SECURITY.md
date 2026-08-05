# Security Policy

Security fixes target the latest release and `main`. Report vulnerabilities privately through [GitHub Security Advisories](https://github.com/Linxiushen/evogate/security/advisories/new).

EvoGate does not execute model-generated code in its core evolution loop. Providers, evaluators, datasets, mutation plugins, prompts, and outputs remain untrusted. API credentials are read from environment variables and should use least privilege. Experiment archives may contain sensitive prompts and responses; redact them before sharing. The dashboard has no authentication and binds to loopback by default.
