#!/usr/bin/env python3
"""Minimal E2B smoke test: commands.run + run_code, then kill the sandbox."""

from __future__ import annotations

import os
import sys

from e2b_code_interpreter import Sandbox


def main() -> int:
    if not os.environ.get("E2B_API_KEY"):
        print("error: E2B_API_KEY is not set", file=sys.stderr)
        return 1

    sbx = None
    try:
        sbx = Sandbox.create(timeout=60)
        cmd = sbx.commands.run("echo hello-from-e2b")
        if cmd.exit_code != 0:
            print(f"commands.run failed: {cmd.stderr}", file=sys.stderr)
            return 1
        print(f"commands.run: {(cmd.stdout or '').strip()}")

        execution = sbx.run_code("print(17 * 3 + 4)")
        stdout = "".join(execution.logs.stdout) if execution.logs and execution.logs.stdout else ""
        if execution.error:
            print(f"run_code failed: {execution.error}", file=sys.stderr)
            return 1
        print(f"run_code: {stdout.strip()}")
        print("hello_world=PASS")
        return 0
    finally:
        if sbx is not None:
            sbx.kill()
            print("sandbox_killed=yes")


if __name__ == "__main__":
    raise SystemExit(main())
