#!/usr/bin/env python3
"""Route the data checkout to AS4's authoritative setup or research entry."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

DATA_ROOT = Path(__file__).resolve().parents[1]


def is_as4(path):
    try:
        state = json.loads((path / "research/STATE.json").read_text(encoding="utf-8"))
        return (state.get("project_id") == "as4-classification"
                and (path / "research/plan_ja.tex").is_file()
                and (path / "papers/as4.tex").is_file())
    except (OSError, ValueError):
        return False


def find_as4(explicit=None):
    given = explicit or os.environ.get("AS4_REPO_ROOT")
    if given:
        path = Path(given).expanduser().resolve()
        if not is_as4(path):
            raise ValueError("AS4_REPO_ROOT/--as4-root does not identify an AS4 checkout")
        return path
    nearby = DATA_ROOT.parent / "as4"
    if is_as4(nearby):
        return nearby.resolve()
    candidates = [Path("/workspace/as4"), Path("/workspaces/as4"), Path("/workspace/repos/as4"), Path("/repos/as4")]
    current = Path.cwd().resolve()
    for parent in (current, *list(current.parents)[:4]):
        candidates.extend((parent, parent / "as4"))
    found = {path.resolve() for path in candidates if is_as4(path)}
    if len(found) != 1:
        raise ValueError("select both repositories, or set AS4_REPO_ROOT to the intended as4 checkout")
    return found.pop()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as4-root")
    parser.add_argument("--setup", action="store_true", help="delegate to the AS4 environment installer")
    parser.add_argument("--plan", action="store_true", help="show setup plan only; requires --setup")
    parser.add_argument("--json", action="store_true", help="JSON research entry; unavailable with --setup")
    args = parser.parse_args(argv)
    if args.plan and not args.setup:
        parser.error("--plan requires --setup")
    if args.json and args.setup:
        parser.error("--json is for the research entry, not setup")
    try:
        root = find_as4(args.as4_root)
        name = "cloud_codex_setup.sh" if args.setup else "cloud_research_start.py"
        entry = root / "scripts" / name
        if not entry.is_file():
            raise ValueError(f"as4 is missing scripts/{name}; use its current main")
        environment = dict(os.environ, AS4_REPO_ROOT=str(root), AS4_DATA_ROOT=str(DATA_ROOT))
        command = (["bash", str(entry)] if args.setup else [sys.executable, str(entry)])
        command += ["--root", str(root), "--data-root", str(DATA_ROOT)]
        if args.plan:
            command.append("--plan")
        if args.json:
            command.append("--json")
        return subprocess.call(command, cwd=root, env=environment)
    except (OSError, ValueError) as exc:
        print(f"BLOCKED_INPUT: {exc}", file=sys.stderr)
        return 20


if __name__ == "__main__":
    raise SystemExit(main())
