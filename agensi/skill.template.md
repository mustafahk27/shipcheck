---
name: shipcheck
description: Use when the user wants a pre-deployment infrastructure audit — says "shipcheck", "check my infra", "ready to deploy?", "audit my configs", or is about to deploy. Scans Dockerfiles, docker-compose, K8s manifests, GitHub Actions/GitLab CI, nginx configs, and .env files for secrets, misconfigurations, and quality problems.
summary: Checks your Docker, Kubernetes, CI and .env files for leaked secrets and risky settings before you deploy, then fixes the simple ones.
version: 1.0.0
tags: [devops, security, docker, kubernetes, ci-cd, deployment]
keywords: [infrastructure audit, dockerfile, docker-compose, github actions, gitlab ci, secrets, env files, pre-deploy check]
use_cases:
  - Check a project for problems before deploying it
  - Find passwords and API keys left in config files
  - Clean up a Dockerfile, compose file or CI workflow
---

# shipcheck — pre-flight infrastructure audit

Audits the repo's infrastructure files before deployment and renders a
color-coded terminal report of everything that could kill prod.

**Requires:** Python 3.9+ (standard library only) and access to the user's
project files. Git is optional; it is used to tell whether `.env` files are
committed. The scripts make no network calls.

## How to run

The three scripts are standalone and pass JSON through a pipe. Write the ones
you need, unchanged, to temporary files. `$AUDIT`, `$REPORT` and `$FIX` below
stand for those temporary paths; `<repo-root>` is the user's project root.

**Report** — needs `scripts/audit.py` and `scripts/report.py`:

```bash
python3 "$AUDIT" <repo-root> | FORCE_COLOR=1 python3 "$REPORT" <repo-root>
```

- Exit code 1 means CRITICAL or HIGH findings exist; it is not an error.
- Show the script's output verbatim — it is already formatted.
- Add `--export` after `<repo-root>` on the report side to also write
  `shipcheck-report.md` (markdown table, PR-ready) into the repo root.
- For raw findings, run the audit script without the pipe.

**Auto-fix** — needs `scripts/audit.py` and `scripts/fix.py`:

```bash
python3 "$AUDIT" <repo-root> | python3 "$FIX" <repo-root> --dry-run
python3 "$AUDIT" <repo-root> | python3 "$FIX" <repo-root>
```

The first previews the edits, the second applies them. Always start each
command with a fresh audit: findings carry line numbers, which move after edits.

## Workflow

1. Run the report command against the user's repo root and show the output.
2. If the user asks why a finding matters or how to fix it properly, load the
   matching reference for full context and remediation patterns:
   - `references/docker-rules.md` — Dockerfile + docker-compose rules
   - `references/k8s-rules.md` — Kubernetes manifest rules
   - `references/ci-rules.md` — GitHub Actions / GitLab CI rules
   - `references/secrets-patterns.md` — secret-detection regexes and rotation guidance
3. After showing the report, offer to:
   - auto-fix the mechanical findings
   - export `shipcheck-report.md` for PR attachment
   - fix the remaining findings directly (start with CRITICAL, then HIGH)
4. If the user already asked for fixes or an export, do it immediately.

## Auto-fix

Two tiers. The fix script applies **tier 1** — small deterministic edits:

- add `restart: unless-stopped` to compose services
- bind published database/cache ports to `127.0.0.1`
- add `needs: [<upstream jobs>]` to deploy jobs
- gate workflow jobs with `if: github.event.pull_request.draft == false`
- add `.env` to `.gitignore`

**Tier 2** is you. The fix script then lists findings that need judgment —
fix them by editing the files yourself, per the references:

- `unpinned-latest` / `no-digest-pin` — pick a concrete current version tag for
  the image (check what major version the project actually uses before pinning)
- `runs-as-root` — add a `USER`; verify the app doesn't need root-owned paths first
- `no-healthcheck` — write a HEALTHCHECK against the app's real port/endpoint
- `no-resource-limits` — add CPU/memory limits sized to the workload
- `secret-echoed` — remove the echo; pass the secret via env to the step that needs it
- `hardcoded-secret` — replace the literal with an env reference, add the var to
  the right secret store, and TELL THE USER the old value must be rotated
- `no-ci-caching` — add the cache config that matches their setup (setup-node
  `cache:`, actions/cache, buildx `--cache-from`)

Show a diff of what you changed, then re-run the report to prove the findings
are gone. Never fix `hardcoded-secret` by just deleting the line — the value
lives in git history; rotation is the fix.

## Interpreting findings

- **CRITICAL** (hardcoded secrets, committed .env) — block the deploy. Any exposed
  credential must be **rotated**, not just removed: it lives in git history.
- **HIGH** (root containers, :latest, no healthcheck, no resource limits, echoed secrets) — fix before shipping.
- **MEDIUM/LOW** — quality and speed; fix opportunistically.

False positives happen (e.g. example values that look like credentials). When a
secret finding looks like a placeholder, say so rather than demanding rotation —
but verify by reading the flagged line first.
