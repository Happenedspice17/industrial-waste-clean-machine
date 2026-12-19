# Engineering log — 2026-12-19 Claude Code instructions audit

- **Problem:** Claude Code instructions asked before every commit/push/merge, a hook blocked pushes of any branch whose name contained develop or main, and a gatekeeper agent repeated what CI already checks, so sessions stopped early and waited for approvals that never come (the owner does not review GitHub).
- **Hypothesis:** Fewer approval stops and false blocks, plus explicit "done = verified" rules, let sessions finish tasks end to end without losing the graded engineering process.
- **Change:** CLAUDE.md compacted with a Complete work section and verification commands; settings.json no longer asks for git/gh; hook rewritten to block only force/direct pushes to protected branches, commits on them, --no-verify, rm -rf outside the repo and secrets; git-gatekeeper agent and START-HERE.md removed; data.py log adds the README index row.
- **Evidence:** python tools/check_all.py passes; 19 hook cases in tests/test_tools.py; data.py log used to create this entry.
- **Reasoning:** Branch protection and the `policy`/`python` CI checks already gate merges; local asks and the gatekeeper agent added no protection. Real-damage guards (force push, protected branches, secrets, rm -rf outside the repo) stay in the hook.
- **Result:** Fixed context ~13.8 KB to ~12.8 KB; engineering process (DoD table, ISO, FMEA, WCCA, SCCAF, ADR, log) unchanged.
- **Commits:** c317465 chore(ci): leaner Claude instructions, hook that blocks only real damage
