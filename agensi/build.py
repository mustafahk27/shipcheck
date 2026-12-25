#!/usr/bin/env python3
"""Build the Agensi package: dist/shipcheck-agensi.zip

Agensi runs every script alone from a temporary file, so scripts can't import
each other. This generates standalone versions of ../scripts, chained by pipe:

  audit.py <root> | report.py <root> [--export] [--json]
  audit.py <root> | fix.py <root> [--dry-run]

Every substitution must match exactly once, so a source change that would
silently break the package fails the build instead.
"""

import ast
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DIST = os.path.join(REPO, "dist")
MAX_SCRIPT_BYTES = 20000
REFERENCES = ("ci-rules.md", "docker-rules.md", "k8s-rules.md", "secrets-patterns.md")

AUDIT_HEADER = '''#!/usr/bin/env python3
"""shipcheck audit — finds infrastructure files and runs every rule on them.

Usage: python3 audit.py [path]
Prints JSON for report.py or fix.py: {"scanned": [...], "findings": [...]}

Read-only and offline. Runs `git ls-files` / `git check-ignore` to see whether
.env files are committed.
"""

import json
import os
import re
import subprocess
import sys

'''

REPORT_DOC = '''"""shipcheck report — renders the audit as a color-coded terminal report.

Reads audit.py's JSON on stdin:
  python3 audit.py <path> | python3 report.py <path>            terminal report
  python3 audit.py <path> | python3 report.py <path> --export   also writes shipcheck-report.md
"""'''

FIX_DOC = '''"""shipcheck auto-fix — applies safe, deterministic fixes for findings.

Reads audit.py's JSON on stdin:
  python3 audit.py <path> | python3 fix.py <path> --dry-run   show planned edits only
  python3 audit.py <path> | python3 fix.py <path>             apply them

  no-restart-policy       add `restart: unless-stopped` to the service
  exposed-port            bind the published port to 127.0.0.1
  missing-needs           add `needs: [<other jobs>]` to the deploy job
  draft-pr-full-pipeline  gate each job with `if: ... draft == false`
  env-committed           add .env to .gitignore
"""'''


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as f:
        return f.read()


def sub(src, old, new):
    count = src.count(old)
    if count != 1:
        raise SystemExit("build: expected 1 match, found {}: {!r}".format(count, old))
    return src.replace(old, new)


def segment(src, name):
    """Source of one top-level function or assignment."""
    for node in ast.parse(src).body:
        names = [getattr(node, "name", None)]
        names += [getattr(t, "id", None) for t in getattr(node, "targets", [])]
        if name in names:
            return ast.get_source_segment(src, node)
    raise SystemExit("build: {} not found".format(name))


def replace_docstring(src, doc):
    return sub(src, '"""{}"""'.format(ast.get_docstring(ast.parse(src), clean=False)), doc)


def after(src, marker):
    sub(src, marker, "")  # asserts uniqueness
    return src.split(marker)[1].lstrip("\n")


def build_audit(scan_src, rules_src):
    scan_body = after(scan_src, "import sys\n").split("\ndef main():")[0].rstrip()
    rules_body = sub(after(rules_src, "import scan\n"), "scan.scan(root)", "scan(root)")
    return AUDIT_HEADER + scan_body + "\n\n\n" + rules_body


def build_report(report_src, fix_src):
    src = replace_docstring(report_src, REPORT_DOC)
    src = sub(src, "import fix as autofix\nimport rules\n", segment(fix_src, "FIXABLE_RULES") + "\n")
    src = sub(src, "autofix.FIXABLE_RULES", "FIXABLE_RULES")
    src = sub(src, '    apply_fixes = "--fix" in args\n', "")
    start, end = "    if apply_fixes:\n", "    result = rules.run(root)\n"
    sub(src, start, "")
    src = src.split(start)[0] + end + "\n" + after(src, end)
    src = sub(src, end, "    result = json.load(sys.stdin)\n")
    src = sub(src, "auto-fixable — run `/shipcheck --fix`", "auto-fixable — ask your agent to apply them")
    return sub(src, "Run `/shipcheck --export` to save as shipcheck-report.md",
               "Ask for an export to save this as shipcheck-report.md")


def build_fix(fix_src, rules_src):
    src = replace_docstring(fix_src, FIX_DOC)
    src = sub(src, "\nimport rules\n", "")
    src = sub(src, "result = rules.run(root)", "result = json.load(sys.stdin)")
    src = src.replace("rules.parse_actions_jobs", "parse_actions_jobs")
    src = sub(src, "def child_indent(", segment(rules_src, "parse_actions_jobs") + "\n\n\ndef child_indent(")
    return sub(src, "Ask Claude to fix these, or see references/ for remediation patterns.",
               "Ask your agent to fix these.")


def main():
    scan_src, rules_src = read("scripts", "scan.py"), read("scripts", "rules.py")
    report_src, fix_src = read("scripts", "report.py"), read("scripts", "fix.py")

    files = {
        "SKILL.md": read("agensi", "skill.template.md"),
        "scripts/audit.py": build_audit(scan_src, rules_src),
        "scripts/report.py": build_report(report_src, fix_src),
        "scripts/fix.py": build_fix(fix_src, rules_src),
    }
    for name in REFERENCES:
        files["references/" + name] = read("references", name)

    for path, text in files.items():
        if path.endswith(".py"):
            compile(text, path, "exec")
            size = len(text.encode("utf-8"))
            if size > MAX_SCRIPT_BYTES:
                raise SystemExit("build: {} is {} bytes (max {})".format(path, size, MAX_SCRIPT_BYTES))

    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "shipcheck-agensi.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path, text in files.items():
            z.writestr(path, text)
            print("{:>6}  {}".format(len(text.encode("utf-8")), path))
    print("→ " + os.path.relpath(out, REPO))


if __name__ == "__main__":
    main()
