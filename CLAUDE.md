# CLAUDE.md — Autonomous Industrial Waste Cleaning and Separation Robot

Mobile robot that cleans lubricant and metal chips from a machining-plant floor at shift change, separates ferrous
chips and coarse solids from the liquid on board, compacts the chips and stores both streams apart. Capstone of
*Proyecto Mecatrónico I/II*, Universidad Panamericana (Mexico). Semester 2 (PM2) starts Jan 2027.

- Controller: **Arduino UNO Q 2 GB (ABX00162)** — STM32U585 MCU (Zephyr + Arduino core, real time) + QRB2210 MPU
  (Debian, Python), linked by the Arduino Bridge (RPC).
- Status (Dec 2026, v0.3.x): **initial design, not frozen**. No prototype. Next gate: suction rig TP-S02 (brush +
  degreaser + wet trap) validates the collection concept (ADR-0004). TP-S01 led to low-dose degreaser (ADR-0008).
- Team (7): Franco Zavala Morgan · María Ruiz Mejía · Manuel Harari López · Ian Carlo Olivares Chávez · Carlos
  Emiliano Escamilla Garibay · Luis Roberto Sánchez Salgado · Juan Manuel Vásquez Paniagua. Advisor: Dr. Hiram
  Eredín Ponce Espinosa.
- Code, commits, docs, deliverables in **English**; keep Spanish proper names (NOM titles). Owner talks in Spanish.

## Complete work (Trabajo completo)

Charles does not review GitHub: what you deliver is what stays.
- **Finish, don't stop at step one.** A task ends when the result exists and you verified it: run the script, test,
  render or build, read the output, fix what fails, then report.
- **If something fails, find another way** (other command, script or source) before saying it can't be done. Say
  what you tried.
- **Decide what is reversible yourself** (names, folders, format, sensible defaults); state the choice in one line.
  Ask only about what costs money, gets published or cannot be undone.
- **PRs:** branch → commit → PR → wait for checks → if green, squash-merge yourself and delete the branch. If a check
  fails, fix it on the same branch; never disable it.
- **Leave the repo better than you found it:** a missing or wrong route, script or rule gets fixed in the same PR
  (Ask → Do table below, `tools/README.md`, `MAPA.md`).
- **Close with the next step:** say what comes next; if it is reversible and inside the repo, do it.

## Where things are

`MAPA.md` maps every folder (`python tools/mapa.py <folder>` for detail); start there, not with find/ls. Key files:
`docs/00-project-context.md` (all project facts: requirements, modules, BOM, interfaces, metrics, economics, open
decisions) · `docs/01-lessons-learned.md` (21 lessons from the UNO Q maze robot — **apply by default**) ·
`docs/02-architecture.md` (MCU/Linux split, states, safety chain) · `docs/03-standards-matrix.md` (ISO/IEC/NOM) ·
`docs/07-glossary.md` (check before naming things) · `docs/08-sccaf.md` · `requirements/requirements.yaml` (single
source of truth) · `risk/` (DFMEA, PFMEA, SCCAF, WCCA, DFMA) · `docs/adr/` · `docs/test-reports/` ·
`docs/engineering-log/` · `docs/templates/`.

## Engineering rules (non-negotiable)

1. **Safety does not depend on software.** E-stop opens the main relay coil in hardware. Never move a safety
   function into code only; never remove the watchdog, current limits, float shut-off or force limit.
2. **Split by timing, not complexity.** MCU runs each motion order and stops by itself on obstacle, bumper, stale
   command or fault. Linux decides. Linux late → robot stops, never keeps moving on old commands.
3. **Requirements first.** Every feature, test and part traces to an ID in `requirements.yaml`; missing → write it
   (`/req`).
4. **No claims without evidence.** Numbers are "estimate", "simulation" or "measured (date, conditions)". Never
   present simulation as a physical test. Mark inferences "(deduced)".
5. **Thresholds from measured data**: midpoint of two real readings, never CAD or datasheet alone.
6. **One bad reading never changes state**: min-of-3, confirm jumps on 2 reads, capped vote counters.
7. **Simulate before tuning; log every run raw** (~20 Hz sensors + every decision); the simulator must reproduce
   field failures.
8. **Measure real parts before CAD.** Parametric OpenSCAD, parameters in `cad/params/*.json`.
9. **Removing code is engineering.** Delete dead paths rather than add flags.
10. A request that contradicts a lesson or a rule here: **say so, then proceed the safe way.**
11. **Time estimates are for people.** When you estimate how long something takes, count the team doing it by hand,
    not you.

## Definition of done (the professor grades this process)

Write the artifacts that apply in the same PR; for the rest put "N/A: <reason>" in the PR body.

| Task touches | Required artifacts |
|---|---|
| Any behavior | Requirement SR-xxx (`/req`) + test protocol and report (`docs/test-reports/`) |
| Part or assembly | DFMA worksheet (`/dfma`) + DFMEA rows (`/fmea`) + measured dimensions before CAD |
| Process step (build, assembly, operation) | PFMEA rows (`/fmea`) |
| Wiring, power, sensor interface | WCCA (`/wcca`) |
| Safety function | DFMEA + ISO/NOM check (`/iso`) + re-verification test |
| DFMEA row classed YC/YS | SCCAF entry (`risk/sccaf.csv`, `docs/08-sccaf.md`) |
| Camera, web UI, RPC, RFID, network, logs, dependencies, CI | Security review + threat model (`/security`) |
| Decision between options | ADR (`/adr`) |
| Design, test or deliverable change | Engineering log entry (`data.py log`) |
| Every PR | `CHANGELOG.md` entry under Unreleased (CI-checked) |

Course deliverables: BMC/economics `/bmc` `/econ` · impact matrix `/impact` · SDG `/sdg` · pre-PR review `/review`.
Expert subagents in `.claude/agents/` (pick by description; give them the key facts; verify their dates, order of
events and commands before integrating; subagents never commit — you do).

## Git and PRs

- Branch from `develop`: `claude/<desc>` or `<type>/<desc>` (`feature fix hw cad docs test sim refactor chore exp`).
- Commit: Conventional Commits `type(scope): subject` (`python tools/check_commit_msg.py "<title>"`); body
  `Refs: SR-xxx` when behavior changes.
- PR to `develop` via `gh api repos/Happenedspice17/industrial-waste-clean-machine/pulls`. Body = PR template;
  CI (`policy`) needs an `SR-xxx` or `N/A (tooling)` and the `## Evidence` heading. Title is a Conventional Commit.
- Open the PR, then add the CHANGELOG entry with its number (`data.py changelog --pr N …`) and push.
- Required checks: `policy`, `python` (+ `firmware`, `cad` when those paths change). Green → squash-merge yourself.
- Release to `main` only from `release/vX.Y.Z` (or `hotfix/*`): `data.py release X.Y.Z --title "…"` on the
  release branch → PR to `main` → merge → PR `main` back into `develop`.
- Never: force push or push to `main`/`develop`, `--no-verify`, secrets or raw logs in git (hook enforces).

## Ask → Do

| Ask | Do |
|---|---|
| Where is something? | `MAPA.md` → `python tools/mapa.py <folder>` |
| Project status (version, Unreleased, reqs, top risks, tests, last log) | `python tools/data.py status` |
| A requirement / a module's requirements | `python tools/data.py req SR-004` · `req --module M3` · `req --status draft` |
| Top risks / one FMEA row | `python tools/data.py fmea --top 5` · `fmea F-004` · `fmea --pfmea` |
| CHANGELOG entry | `python tools/data.py changelog --pr N --type feat --title "…" --change "…" --validation "…" --refs "SR-001"` |
| Engineering-log entry | `python tools/data.py log <topic> --problem "…" --change "…" --result "…"` |
| Release | `python tools/data.py release 0.4.0 --title "…"` (moves Unreleased, bumps `pyproject.toml`) |
| Economics / WCCA / DFMA | `python tools/econ.py` · `python tools/wcca.py risk/wcca.yaml` · `python tools/dfma.py risk/dfma/<x>.csv` |
| Verify everything (done = this passes) | `python tools/check_all.py` (branch, traceability, DFMEA, PFMEA, WCCA, ruff, pytest) |
| Tests only / lint only | `python -m pytest -q` · `ruff check . && ruff format --check .` |
| Render a CAD part | `bash cad/tools/render.sh cad/parts/<part>.scad` (needs OpenSCAD; CI `cad` renders every part on PRs) |
| Rebuild the final report | `bash docs/final-report/build.sh` (pandoc + Node/Playwright; see its README) |
| After adding/moving/deleting files | `python tools/mapa.py` and commit `MAPA.md` |

`--json` on `status`, `req`, `fmea` gives machine output. New repeated read/write → add a `data.py` subcommand with
a test in `tests/test_tools.py` and a row here. Open raw files only when no script covers the question.

## Key numbers (do not re-derive unless inputs change)

Speed ≤ 0.38 m/s (0.15 m/s cleaning) · battery 12 V 24 Ah SLA, 144 Wh usable (50 % DoD) · ≈165 W average load
(incl. dosing pump) → ≈52 min · listed BOM MXN 15,849.50 (17,530.50 with tooling; ≈20,160 with 15 % contingency)
+ ≈1,000 dosing estimate → ≈21,310 · degreaser ≈20 mL/m² (estimate, ADR-0008) · metrics: M1 recovery ≥85 %,
M2 purity ≥95 % liquid / ≥90 % solids, M3 coverage ≥100 m²/h with 0 incidents · simulation: 96 % coverage,
25.6 min, 167 m²/h, 68 Wh per cycle in a 12×8 m cell.
