#!/usr/bin/env python3
"""Claude Code PreToolUse hook: block only the Bash commands that cause real damage.

Blocks: force push or deletion of main/master/develop, direct push to them (use a PR), commits on them,
`--no-verify`, `rm -rf` outside the repo and the temp dir, and `git add` of secret files. Everything else runs.
Reads the hook JSON from stdin. Exit code 2 blocks the tool call and shows stderr to Claude.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

PROTECTED = {"main", "master", "develop"}
SECRET = re.compile(r"(^|/)(\.env(\..+)?|.+\.pem|.+\.key|id_(rsa|ed25519|ecdsa)|secrets(/.*)?)$")
ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2]).resolve()
SCRATCH = {Path("/tmp").resolve(), Path(tempfile.gettempdir()).resolve()}  # noqa: S108 (allow-list, not a write)


def current_branch() -> str:
    try:
        out = subprocess.run(
            ["git", "branch", "--show-current"], capture_output=True, text=True, check=False, timeout=5
        )
        return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def segments(command: str) -> list[list[str]]:
    """Split a shell line on ; && || | and tokenize each part (best effort)."""
    out = []
    for part in re.split(r"\s*(?:;|&&|\|\||\|)\s*", command):
        try:
            toks = shlex.split(part)
        except ValueError:
            toks = part.split()
        if toks:
            out.append(toks)
    return out


def git_args(toks: list[str]) -> tuple[str, list[str]] | None:
    """Return (subcommand, args) for a git call, skipping `git -C dir` / `-c k=v` options."""
    if not toks or Path(toks[0]).name != "git":
        return None
    i = 1
    while i < len(toks) and toks[i].startswith("-"):
        i += 2 if toks[i] in {"-C", "-c"} else 1
    return (toks[i], toks[i + 1 :]) if i < len(toks) else None


def check_push(args: list[str], branch: str) -> str | None:
    force = any(a in {"-f", "--force"} or a.startswith("--force-with-lease") for a in args)
    delete = "-d" in args or "--delete" in args
    refs = [a for a in args if not a.startswith("-")][1:]  # first positional is the remote
    targets = {r.lstrip("+").split(":")[-1].removeprefix("refs/heads/") for r in refs} or {branch}
    hit = targets & PROTECTED
    if hit and (force or delete or any(r.startswith("+") for r in refs)):
        return f"Blocked: force push or deletion of {', '.join(sorted(hit))}."
    if hit:
        return f"Blocked: direct push to {', '.join(sorted(hit))}. Push a work branch and open a PR."
    return None


def check_rm(toks: list[str]) -> str | None:
    short = "".join(t[1:] for t in toks[1:] if t.startswith("-") and not t.startswith("--"))
    recursive = "r" in short.lower() or "--recursive" in toks
    if not (recursive and ("f" in short or "--force" in toks)):
        return None
    for t in toks[1:]:
        if t.startswith("-"):
            continue
        p = Path(os.path.expanduser(t))
        p = (p if p.is_absolute() else Path.cwd() / p).resolve()
        inside = [base for base in {ROOT, *SCRATCH} if base in p.parents]
        if not inside:
            return f"Blocked: rm -rf outside the repo and the temp dir, or of a root itself ({t})."
    return None


def check(command: str, branch: str) -> str | None:
    for toks in segments(command):
        if Path(toks[0]).name == "rm":
            msg = check_rm(toks)
            if msg:
                return msg
        g = git_args(toks)
        if not g:
            continue
        sub, args = g
        if "--no-verify" in args:
            return "Blocked: --no-verify skips the project checks. Fix the failing check instead."
        if sub == "push":
            msg = check_push(args, branch)
            if msg:
                return msg
        if sub == "commit" and branch in PROTECTED:
            return f"Blocked: do not commit on '{branch}'. Create a branch: git switch -c claude/<desc>."
        if sub == "add" and any(SECRET.search(a) for a in args if not a.startswith("-")):
            return "Blocked: that file looks like a secret (.env, key, secrets/). Never commit secrets."
    return None


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    command = (data.get("tool_input") or {}).get("command", "")
    if not command:
        return 0
    msg = check(command, current_branch())
    if msg:
        print(msg, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
