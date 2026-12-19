# Contributing

## Flow
1. Optional: open an issue (requirement, bug or risk template) and put its number in the branch name.
2. Branch from `develop`: `git switch -c <type>/<issue>-<short-desc>` (issue optional) or `claude/<desc>`
   types: feature, fix, hw, cad, docs, test, sim, refactor, chore, exp · release/vX.Y.Z · hotfix/<issue>-<desc>.
3. Commit with Conventional Commits: `type(scope): subject` (types: feat, fix, docs, test, refactor, perf, build, ci,
   chore, revert, hw, cad, sim, req, risk; scope: m1..m9, fw, linux, sim, cad, req, docs, ci). Body: `Refs: SR-xxx`.
4. `python tools/check_all.py` must pass. Open a PR to `develop` with the template filled and a `CHANGELOG.md` entry
   (`python tools/data.py changelog --pr N …`). When the `policy` and `python` checks are green, squash-merge
   (0 approvals while the owner is the only writer; Claude merges its own PRs) and delete the branch.
5. Releases: `release/vX.Y.Z` (`python tools/data.py release X.Y.Z --title "…"`) → PR to `main` → tag → PR `main`
   back into `develop`. Mark the demo version as final in README (lesson 21).

Never: commit on `main`/`develop`, force push them, `--no-verify`, commit secrets or raw logs (use release assets).

## Setup
```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pre-commit install --hook-type pre-commit --hook-type commit-msg
```
