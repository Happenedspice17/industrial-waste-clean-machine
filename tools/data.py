#!/usr/bin/env python3
"""One entry point for the project data Claude (and the team) read and write most.

Each subcommand does a whole read or write in one call, so a session runs one command instead of opening and
editing several files by hand. Plain Python, no network. Add ``--json`` to the read commands for machine output.

    python tools/data.py status                        # version, Unreleased entries, requirements, top risks, tests
    python tools/data.py req SR-004                    # one requirement (also: --module M3, --status draft)
    python tools/data.py fmea --top 5                  # DFMEA by RPN (also: F-004, --pfmea)
    python tools/data.py changelog --pr 25 --type feat --title "..." --change "..." --validation "..." --refs "..."
    python tools/data.py log suction-rig-results       # new engineering-log entry from the template
    python tools/data.py release 0.4.0 --title "..."   # Unreleased -> dated heading, pyproject version
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

try:
    from tools import fmea as fmea_tool
except ImportError:  # run as a plain script: python tools/data.py
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import fmea as fmea_tool  # type: ignore[import-not-found,no-redef]

ROOT = Path(__file__).resolve().parents[1]
REQS = ROOT / "requirements" / "requirements.yaml"
DFMEA = ROOT / "risk" / "dfmea.csv"
PFMEA = ROOT / "risk" / "pfmea.csv"
CHANGELOG = ROOT / "CHANGELOG.md"
PYPROJECT = ROOT / "pyproject.toml"
LOG_DIR = ROOT / "docs" / "engineering-log"
LOG_TEMPLATE = ROOT / "docs" / "templates" / "engineering-log.md"
TEST_DIR = ROOT / "docs" / "test-reports"
TYPES = ("feat", "fix", "docs", "test", "refactor", "perf", "build", "ci", "chore", "style", "release")


def today() -> str:
    return dt.date.today().isoformat()


def out(data: Any, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
    elif isinstance(data, list):
        for item in data:
            print(item if isinstance(item, str) else " | ".join(f"{k}: {v}" for k, v in item.items()))
    else:
        print(data)


# ---------- reads ----------


def version() -> str:
    m = re.search(r'^version\s*=\s*"([^"]+)"', PYPROJECT.read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else "?"


def unreleased(text: str | None = None) -> list[str]:
    text = text if text is not None else CHANGELOG.read_text(encoding="utf-8")
    block = text.split("## Unreleased", 1)[1].split("\n## ", 1)[0] if "## Unreleased" in text else ""
    return [ln[4:].strip() for ln in block.splitlines() if ln.startswith("### ")]


def requirements() -> list[dict[str, Any]]:
    data = yaml.safe_load(REQS.read_text(encoding="utf-8"))
    return list(data.get("system", []))


def cmd_req(a: argparse.Namespace) -> int:
    rows = requirements()
    if a.id:
        rows = [r for r in rows if r["id"].upper() == a.id.upper()]
        if not rows:
            print(f"{a.id}: not found", file=sys.stderr)
            return 1
        out(rows[0] if a.json else yaml.safe_dump(rows[0], allow_unicode=True, sort_keys=False).strip(), a.json)
        return 0
    if a.module:
        rows = [r for r in rows if str(r.get("module", "")).upper() == a.module.upper()]
    if a.status:
        rows = [r for r in rows if r.get("status") == a.status]
    if a.json:
        out(rows, True)
    else:
        out([f"{r['id']} [{r.get('module', '-')}/{r.get('status', '-')}] {r['text']}" for r in rows], False)
    return 0


def fmea_rows(pfmea: bool) -> list[dict[str, str]]:
    return fmea_tool.load(PFMEA if pfmea else DFMEA)


def cmd_fmea(a: argparse.Namespace) -> int:
    rows = fmea_rows(a.pfmea)
    if a.id:
        hit = [r for r in rows if r.get("id", "").upper() == a.id.upper()]
        if not hit:
            print(f"{a.id}: not found", file=sys.stderr)
            return 1
        out(hit[0] if a.json else [f"{k}: {v}" for k, v in hit[0].items()], a.json)
        return 0
    ranked, errors = fmea_tool.analyze(rows)
    by_id = {r["id"]: r for r in rows}
    top = []
    for rid, rpn, s, cls in ranked[: a.top]:
        r = by_id[rid]
        top.append(
            {"id": rid, "rpn": rpn, "S": s, "class": cls, "mode": r["failure_mode"], "status": r.get("status", "")}
        )
    if a.json:
        out({"top": top, "errors": errors}, True)
    else:
        out([f"{t['id']} RPN {t['rpn']} S{t['S']} {t['class'] or '-'} [{t['status']}] {t['mode']}" for t in top], False)
        for e in errors:
            print(f"ERROR {e}", file=sys.stderr)
    return 1 if errors else 0


def cmd_status(a: argparse.Namespace) -> int:
    reqs = requirements()
    by_status: dict[str, int] = {}
    for r in reqs:
        by_status[r.get("status", "?")] = by_status.get(r.get("status", "?"), 0) + 1
    ranked, _ = fmea_tool.analyze(fmea_rows(pfmea=False))
    open_rows = {r["id"] for r in fmea_rows(pfmea=False) if r.get("status", "open") != "closed"}
    data = {
        "version": version(),
        "unreleased": unreleased(),
        "requirements": by_status,
        "dfmea_top": [f"{rid} RPN {rpn} S{s}" for rid, rpn, s, _ in ranked if rid in open_rows][:5],
        "test_reports": sorted(p.stem for p in TEST_DIR.glob("TP-*.md")),
        "last_log": max((p.name for p in LOG_DIR.glob("20*.md")), default="-"),
    }
    if a.json:
        out(data, True)
        return 0
    print(f"version {data['version']} · Unreleased: {len(data['unreleased'])} entries")
    for u in data["unreleased"]:
        print(f"  - {u}")
    print("requirements: " + ", ".join(f"{k} {v}" for k, v in sorted(by_status.items())))
    print("DFMEA open (S>=9 first): " + "; ".join(data["dfmea_top"]))
    print("test reports: " + ", ".join(data["test_reports"]))
    print(f"last engineering log: {data['last_log']}")
    return 0


# ---------- writes ----------


def changelog_entry(*, pr: int, kind: str, title: str, changes: list[str], validation: str, refs: str, day: str) -> str:
    lines = [f"### #{pr} · {day} · {kind} · {title}"]
    lines += [f"- {c}" for c in changes]
    lines.append(f"- Validation: {validation}. Refs: {refs}.")
    return "\n".join(lines) + "\n"


def insert_unreleased(text: str, entry: str) -> str:
    if "## Unreleased" not in text:
        raise SystemExit("CHANGELOG.md has no '## Unreleased' heading")
    head, rest = text.split("## Unreleased", 1)
    return f"{head}## Unreleased\n\n{entry}\n{rest.lstrip(chr(10))}".rstrip() + "\n"


def cmd_changelog(a: argparse.Namespace) -> int:
    text = CHANGELOG.read_text(encoding="utf-8")
    if re.search(rf"^### #{a.pr} ", text, re.M):
        print(f"#{a.pr} is already in CHANGELOG.md", file=sys.stderr)
        return 1
    entry = changelog_entry(
        pr=a.pr,
        kind=a.type,
        title=a.title,
        changes=a.change,
        validation=a.validation.rstrip("."),
        refs=a.refs.rstrip("."),
        day=a.date,
    )
    CHANGELOG.write_text(insert_unreleased(text, entry), encoding="utf-8")
    print(entry.strip())
    return 0


def git_commits(base: str) -> list[str]:
    res = subprocess.run(
        ["git", "log", "--oneline", f"{base}..HEAD"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    return res.stdout.split("\n")[:20] if res.returncode == 0 else []


def index_row(text: str, day: str, title: str, filename: str) -> str:
    """Add a row to the engineering-log README table, newest first, right under the header separator."""
    row = f"| {day} | [{title}]({filename}) |"
    if f"]({filename})" in text:
        return text
    return re.sub(r"(\|---\|---\|\n)", lambda m: m.group(1) + row + "\n", text, count=1)


def cmd_log(a: argparse.Namespace) -> int:
    slug = re.sub(r"[^a-z0-9]+", "-", a.topic.lower()).strip("-")
    path = LOG_DIR / f"{a.date}-{slug}.md"
    if path.exists():
        print(f"{path.relative_to(ROOT)} already exists", file=sys.stderr)
        return 1
    body = LOG_TEMPLATE.read_text(encoding="utf-8").replace("<YYYY-MM-DD>", a.date).replace("<stage/topic>", a.topic)
    fields = {"Problem": a.problem, "Change": a.change, "Evidence": a.evidence, "Result": a.result}
    for key, value in fields.items():
        if value:
            body = re.sub(rf"(- \*\*{key}:\*\*)[^\n]*", lambda m, v=value: f"{m.group(1)} {v}", body)
    commits = [c for c in git_commits(a.base) if c]
    if commits:
        body = re.sub(r"(- \*\*Commits:\*\*)[^\n]*", lambda m: f"{m.group(1)} " + ", ".join(commits), body)
    path.write_text(body, encoding="utf-8")
    index = LOG_DIR / "README.md"
    if index.exists():
        index.write_text(index_row(index.read_text(encoding="utf-8"), a.date, a.topic, path.name), encoding="utf-8")
    print(path.relative_to(ROOT))
    return 0


def release_text(text: str, ver: str, title: str, summary: str, day: str) -> str:
    head, rest = text.split("## Unreleased", 1)
    block, _, tail = rest.partition("\n## ")
    entries = block.strip()
    if not entries:
        raise SystemExit("Unreleased is empty: nothing to release")
    section = f"## v{ver} · {day} · {title}\n\n" + (f"{summary}\n\n" if summary else "") + entries + "\n\n"
    return f"{head}## Unreleased\n\n{section}## {tail}" if tail else f"{head}## Unreleased\n\n{section}"


def cmd_release(a: argparse.Namespace) -> int:
    ver = a.version.lstrip("v")
    if not re.fullmatch(r"\d+\.\d+\.\d+", ver):
        print("version must look like 0.4.0", file=sys.stderr)
        return 1
    CHANGELOG.write_text(
        release_text(CHANGELOG.read_text(encoding="utf-8"), ver, a.title, a.summary, a.date), encoding="utf-8"
    )
    py = PYPROJECT.read_text(encoding="utf-8")
    PYPROJECT.write_text(re.sub(r'^version\s*=\s*"[^"]+"', f'version = "{ver}"', py, count=1, flags=re.M), "utf-8")
    print(f"v{ver}: Unreleased moved under its heading; pyproject.toml version {ver}")
    return 0


# ---------- CLI ----------


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="tools/data.py", description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("status", help="one-screen project summary")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_status)

    s = sub.add_parser("req", help="read requirements")
    s.add_argument("id", nargs="?")
    s.add_argument("--module")
    s.add_argument("--status", choices=["draft", "approved", "verified"])
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_req)

    s = sub.add_parser("fmea", help="read DFMEA/PFMEA rows ranked by RPN")
    s.add_argument("id", nargs="?")
    s.add_argument("--pfmea", action="store_true")
    s.add_argument("--top", type=int, default=10)
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_fmea)

    s = sub.add_parser("changelog", help="add an entry under Unreleased")
    s.add_argument("--pr", type=int, required=True)
    s.add_argument("--type", choices=TYPES, required=True)
    s.add_argument("--title", required=True)
    s.add_argument("--change", action="append", required=True, help="one bullet; repeat for more")
    s.add_argument("--validation", default="`python tools/check_all.py` passes")
    s.add_argument("--refs", default="N/A (tooling)")
    s.add_argument("--date", default=today())
    s.set_defaults(fn=cmd_changelog)

    s = sub.add_parser("log", help="new engineering-log entry from the template")
    s.add_argument("topic")
    for f in ("problem", "change", "evidence", "result"):
        s.add_argument(f"--{f}")
    s.add_argument("--base", default="origin/develop", help="commits since this ref go in Commits")
    s.add_argument("--date", default=today())
    s.set_defaults(fn=cmd_log)

    s = sub.add_parser("release", help="move Unreleased under a version heading and bump pyproject")
    s.add_argument("version")
    s.add_argument("--title", required=True)
    s.add_argument("--summary", default="")
    s.add_argument("--date", default=today())
    s.set_defaults(fn=cmd_release)
    return p


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    return int(a.fn(a))


if __name__ == "__main__":
    sys.exit(main())
