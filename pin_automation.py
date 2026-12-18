#!/usr/bin/env python3
"""Set up the OpenCode automation that publishes the authoring machine's CLI pin."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

NAME = "Publish OpenCode pin"
COMMAND = "uv run --no-project python publish_opencode_version.py"
AUTOMATIONS = "/api/experimental/automation"


class AutomationError(Exception):
    """The OpenCode service refused the request or could not answer."""


def api(method: str, path: str, data: dict | None = None):
    """Call the running OpenCode service. Its automation API is experimental."""
    command = ["opencode", "api", method, path]
    if data is not None:
        command += ["--data", json.dumps(data)]
    result = subprocess.run(
        command, stdin=subprocess.DEVNULL, capture_output=True,
        encoding="utf-8", errors="replace", timeout=120,
    )
    try:
        answer = json.loads(result.stdout) if result.stdout.strip() else {}
    except json.JSONDecodeError as exc:
        raise AutomationError("OpenCode returned an answer that is not JSON.") from exc
    if result.returncode:
        detail = answer.get("message") if isinstance(answer, dict) else None
        raise AutomationError(detail or result.stderr.strip() or "The OpenCode request failed.")
    return answer.get("data", answer) if isinstance(answer, dict) else answer


def find(call=None) -> dict | None:
    call = call or api
    return next((item for item in call("get", AUTOMATIONS) if item.get("name") == NAME), None)


def ensure(repo: Path, every: str, call=None) -> tuple[dict, bool]:
    """Return the automation and whether this call created it."""
    call = call or api
    found = find(call)
    if found:
        return found, False
    # A shell action must belong to a session. The session allows only this one command.
    session = call("post", "/api/session", {
        "title": NAME,
        "location": {"directory": str(repo)},
        "permissions": [{"action": "shell", "resource": COMMAND, "effect": "allow"}],
    })
    created = call("post", AUTOMATIONS, {
        "name": NAME,
        "sessionID": session["id"],
        "trigger": {"type": "every", "every": every},
        "action": {"type": "shell", "command": COMMAND},
        "timeout": "5 minutes",
    })
    return created, True


def remove(call=None) -> bool:
    call = call or api
    found = find(call)
    if not found:
        return False
    call("delete", f"{AUTOMATIONS}/{found['id']}")
    return True


def describe(item: dict) -> str:
    trigger = item.get("trigger") or {}
    schedule = trigger.get("every") or trigger.get("cron") or trigger.get("at") or "unknown schedule"
    last = (item.get("lastOutput") or "").strip().splitlines()
    parts = [f"{item.get('status', 'unknown')}, every {schedule}, {item.get('runCount') or 0} runs"]
    if last:
        parts.append(f"last result: {last[-1]}")
    return "; ".join(parts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--every", default="6 hours",
                        help='interval for a new automation, such as "6 hours"')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--status", action="store_true", help="report the automation without creating it")
    mode.add_argument("--remove", action="store_true", help="delete the automation")
    args = parser.parse_args(argv)
    repo = Path(__file__).resolve().parent
    try:
        if repo == (Path.home() / ".local/share/opencode-defaults").resolve():
            raise AutomationError("Run this in the defaults authoring checkout, which has write access.")
        if args.remove:
            print("Removed the automation." if remove() else "No automation to remove.")
            return 0
        if args.status:
            found, created = find(), False
            if not found:
                print("No automation is set up. Run this script without options to create it.")
                return 1
        else:
            found, created = ensure(repo, args.every)
    except (AutomationError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"{'Created' if created else 'Found'} automation {found.get('id')}: {describe(found)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
