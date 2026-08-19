# Threat model — ServiceLine AI
**Date:** 18 August 2026  
**Method:** STRIDE on trust boundaries (browser, API, workers, providers, Postgres, Redis).

This document describes threats and mitigations. It is **not** a compliance certification.

| Threat | STRIDE | Mitigation |
| --- | --- | --- |
| Cross-tenant read/write | Elevation / Info disclosure | Immutable org id, RLS, API membership checks, identical 404s |
| BOLA on calls/leads | Elevation | Org scoped queries; UUID guess → 404 |
| Webhook forgery | Spoofing | Raw-body HMAC Retell/Jobber/Stripe |
| OAuth state mix-up | Spoofing | Org-bound state, PKCE S256, 10-minute expiry, one-time consume |
| Token theft | Info disclosure | AES-GCM, key outside DB, rotation CLI |
| Prompt injection | Tampering | Server-side policy; tools ignore caller org IDs; simulation cases |
| Tool-call tenant spoof | Tampering | Call_id mapping only |
| SQL injection | Tampering | SQLAlchemy parameters |
| SSRF via tools | Tampering | No caller-controlled URLs fetched by tools |
| XSS | Tampering | Svelte escaping, CSP |
| CSRF | Tampering | SameSite cookies, CORS allowlist |
| Session fixation | Spoofing | Supabase session rotation on login |
| Open redirects | Spoofing | Allowlist OAuth redirect |
| Credential stuffing | DoS / Elevation | Rate limits, Supabase Auth protections |
| Enumeration | Info disclosure | Uniform 404, no email existence on APIs we control |
| Replay webhooks | Tampering | Timestamp skew + event hash uniqueness |
| Duplicate billing | Tampering | usage_records unique per call; Stripe meter identifier = usage id |
| Leaked recordings | Info disclosure | No stored URLs; role-gated fetch |
| PII in logs | Info disclosure | Redaction middleware |
| Malicious KB upload | Tampering | Type/size limits 5MB text |
| Supply chain | Tampering | Lockfiles, CI dependency/gitleaks |
| Secrets in git | Info disclosure | gitignore, example env only |
| Platform admin escalation | Elevation | Env allowlist, 404 for others, no impersonation |
| Worker cross-tenant | Elevation | Jobs carry org id; never trust payload org without DB check |
| Insecure export | Info disclosure | Authz, expiring artifacts |
| Incomplete deletion | Repudiation | Deletion requests + audit |

Residual legal risk (TCPA, recording consent, state laws) is **owner/counsel**, not closed by engineering.
