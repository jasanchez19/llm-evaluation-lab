# Security policy

Please report suspected vulnerabilities privately through GitHub Security Advisories. Do not open
a public issue containing credentials, personal data, exploit details, or production infrastructure
information.

This repository contains synthetic prompts, responses, and reviews. Never add production tickets,
private evaluation tasks, customer records, model-provider credentials, system prompts, or NDA-bound
material. The evaluator does not need network access or an API key.

Before publishing a change, run:

```bash
python scripts/audit_public.py
gitleaks detect --source . --no-banner --redact
```

