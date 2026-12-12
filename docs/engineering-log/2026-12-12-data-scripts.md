# Engineering log — 2026-12-12 data scripts

- **Problem:** Sessions repeated the same reads and writes (requirements, FMEA rows, CHANGELOG, engineering log, release) by opening files one by one, which costs tokens and invites format mistakes.
- **Hypothesis:**
- **Change:** New tools/data.py with one entry point: status, req, fmea (reads, --json) and changelog, log, release (writes); unit test in tests/test_tools.py; CLAUDE.md section 6 tells Claude to use it first.
- **Evidence:** pytest and ruff pass; every subcommand run against the real files on this branch (writes reverted after the test).
- **Reasoning:**
- **Result:** One command now replaces several file reads or hand edits per task. Tooling only, no requirement or risk changes.
- **Commits:** (hashes) — mark "(deduced)" anything not written in commits or code
