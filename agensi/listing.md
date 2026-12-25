# Agensi listing copy

Fields for agensi.io/dashboard/submit. Upload `dist/shipcheck-agensi.zip`
(build it with `python3 agensi/build.py`). Listing text can't contain links to
other websites, including GitHub.

## Name

Pre-Deploy Check for Docker, Kubernetes & CI

("Shipcheck" is taken: Agensi ignores case and spaces, and "ship check" is live.)

## Summary

Checks your Docker, Kubernetes, CI and .env files for leaked secrets and risky settings before you deploy, then fixes the simple ones.

## What it does

- Finds passwords, API keys and private keys left in your infrastructure files
- Warns when a .env file is committed to git or not ignored
- Flags containers that run as root, use unpinned images or have no health check
- Spots CI problems such as secrets printed in logs and deploys that don't wait for tests
- Fixes the simple issues for you, with a preview first
- Writes a report you can attach to a pull request

## Who it's for

| Who | What they get | A request to try |
|---|---|---|
| Solo developers | A second pair of eyes before going live | "Am I ready to deploy this?" |
| Small teams without a DevOps person | A ranked list of what to fix first | "Audit my Docker and CI files" |
| Reviewers | A report to attach to a pull request | "Check my infra and export the report" |

## Description

Most deploy-day problems are small: a password left in a compose file, a database port open to the outside, a deploy job that doesn't wait for the tests. They are easy to miss because they sit in files nobody rereads.

### How it works

1. It finds the infrastructure files in your project.
2. It runs a fixed set of 13 checks and ranks what it finds as critical, high, medium or low, each with the file, the line and a suggested fix.
3. It offers to fix the simple issues, and can show you the edits first.
4. Your agent helps with the ones that need judgment, such as choosing a version or adding a non-root user.

### Frameworks & tools

Dockerfiles, docker-compose, Kubernetes manifests, GitHub Actions, GitLab CI, nginx configs and .env files.

### Why this beats prompting it yourself

The checks are scripts, so the same files give the same findings every time, with exact line numbers. The scripts make no network calls, and secrets are shortened in the report.

### Use cases

- A last check before a first deploy
- Cleaning up a project you inherited
- Reviewing a pull request that touches Docker or CI files

### Known limitations

It reads files only. It does not inspect running servers, cloud accounts or git history.

## Technical details

Three standalone Python scripts (audit, report, fix), standard library only. The report step exits with code 1 when there are critical or high findings. Writes `shipcheck-report.md` only when you ask for an export. The fix step edits compose files, GitHub Actions workflows and `.gitignore`.

## See it in action

Request: "Check my infra before I deploy"

Result (excerpt from the skill's sample project):

```
🚢 shipcheck — pre-flight audit
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Scanned: 3 files  |  Issues: 21  |  Clean: 0

🔴 [CRITICAL] bad-dockerfile:9
   Hardcoded OpenAI API key detected: sk-proj...
   💡 Fix: Move to an environment variable or secret manager; rotate the exposed credential

🟠 [HIGH] bad-compose.yml:15
   Service "db" uses `postgres:latest` — :latest/no tag is not reproducible
   💡 Fix: Pin to a specific version tag

🟡 [MEDIUM] bad-workflow.yml:28
   Job "deploy" has no `needs:` — it can deploy before tests finish (jobs run in parallel)
   💡 Fix: Add `needs: [test, build]` so deploy waits for upstream jobs

🔴 5 critical  🟠 7 high  🟡 7 medium  🔵 2 low
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔧 7 finding(s) auto-fixable — ask your agent to apply them
```

## Other fields

- **Compatibility note:** Requires Python 3.9+ and an agent that can run scripts in your project. Git recommended.
- **Pricing:** Free
- **Categories:** DevOps & Cloud (first), Security, Code Quality & Review
- **Tags:** devops, security, docker, kubernetes, ci-cd, deployment
- **Permissions:** reads project files; runs Python and git; writes files only for fixes or an export; no network
- **Requires:** Python 3.9+

## Limitations

- nginx and .env files are checked for secrets (and .env for git exposure), not for other settings
- Some findings are false alarms, such as example values that look like passwords
- Kubernetes checks cover missing CPU and memory limits and hardcoded secrets

## FAQ

**Does it change my files without asking?** The audit only reads. Edits happen when you ask for fixes, and you can preview them.

**Does it send my code anywhere?** The scripts make no network calls. Your AI agent sees the report like any other output in your chat.

**It found a real password. Is deleting it enough?** No. If it was ever committed, it is still in git history, so change the password too.

## If the scan flags something

The secret-detection patterns (for example the private key header in
`scripts/audit.py`) are search patterns, not credentials. The `curl` in
`docker-rules.md` and `audit.py` is a suggested HEALTHCHECK that is never run.
