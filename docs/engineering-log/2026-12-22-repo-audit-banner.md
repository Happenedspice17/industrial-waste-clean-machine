# Engineering log — 2026-12-22 repo-audit-banner

- **Problem:** README lacked the owner's standard banner, a contents index and a section for AI agents; .gitignore did not ignore OS junk files; develop was missing the v0.3.1 release commits from main.
- **Hypothesis:** N/A (documentation and repo hygiene, no behavior change).
- **Change:** Back-merged main into develop (#28). Added docs/assets/banner.svg, a contents index and a 'For Claude and other AIs' section to README.md; .DS_Store and Thumbs.db ignored; MAPA.md regenerated.
- **Evidence:** python tools/check_all.py passes; banner rendered to PNG and checked visually; README relative links checked by script.
- **Reasoning:** The owner reads the repo on his phone and wants every repo to follow the same README standard; agents need a short pointer to the map and scripts.
- **Result:** Pass.
- **Commits:** see PR #29 (squash-merged into `develop`).
