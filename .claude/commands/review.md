---
description: Pre-PR review (code safety, security, traceability, git hygiene, docs) — fix findings, then continue the PR flow
---
1. In parallel: `embedded-safety-reviewer` on changed code in `firmware/` or `linux/`; `cybersecurity-engineer` on
   changes to an attack surface (camera, web UI, RPC, RFID, network, logs, dependencies, CI).
2. Git hygiene: `python tools/check_branch.py`; `python tools/check_commit_msg.py "<PR title>"`; PR body follows
   `.github/pull_request_template.md` (SR-xxx or `N/A (tooling)`, `## Evidence`); `CHANGELOG.md` entry present.
3. Definition of done (CLAUDE.md): every applicable artifact written or marked "N/A: <reason>".
4. `python tools/check_all.py`.
Fix every finding you can on the branch, then output what is left ranked by severity and the filled PR body. Then
continue the CLAUDE.md PR flow (push, PR, checks, merge).
