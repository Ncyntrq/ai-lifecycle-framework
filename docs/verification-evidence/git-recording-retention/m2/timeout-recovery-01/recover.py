"""One authorized materialization retry; only destination index-pack gets 180s.

No on-disk helper modification. All environment, arguments and other timeouts are
forwarded unchanged. Restoration is unconditional; a second matching call fails.
"""

import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

SOURCE = Path("E:/source/repos/ai-lifecycle-framework")
EXTERNAL = Path("C:/Users/Nguyen/.codex/visualizations/2026/11/05/01a1ab19-a8b7-7ad3-b569-8f062a67ac38/git-recording-retention-m2")
ROOT = EXTERNAL / "timeout-recovery-01"
SEED = EXTERNAL / "reentry-01/attempt-04/seed"


class ScopedTimeout:
    def __init__(self, runner, target):
        self.runner = runner
        self.target = str(target)
        self.calls = []

    def __call__(self, command, *args, **kwargs):
        match = (
            isinstance(command, list)
            and command[:1] == ["git"]
            and command[-2:] == ["index-pack", "--stdin"]
            and "-C" in command
            and command[command.index("-C") + 1] == self.target
        )
        if not match:
            return self.runner(command, *args, **kwargs)
        if self.calls or kwargs.get("timeout") != 30:
            raise ValueError("unexpected materializer invocation or exhausted one-call budget")
        row = {"command": command, "requested_seconds": 30, "effective_seconds": 180}
        self.calls.append(row)
        began = time.monotonic()
        try:
            result = self.runner(command, *args, **{**kwargs, "timeout": 180})
            row["native_exit"] = result.returncode
            return result
        except subprocess.TimeoutExpired:
            row["status"] = "TIMEOUT; no retry"
            raise
        finally:
            row["elapsed_seconds"] = time.monotonic() - began


def materialize():
    sys.path.insert(0, str(SOURCE / "scripts"))
    import prepare_exact_candidate as helper

    original = subprocess.run
    adapter = ScopedTimeout(original, ROOT / "exact/repo")
    subprocess.run = adapter
    try:
        report = helper.prepare(SEED, ROOT / "exact")
    finally:
        subprocess.run = original
        with (ROOT / "timeout-execution.json").open("x", encoding="utf-8") as stream:
            json.dump({"calls": adapter.calls, "restored": subprocess.run is original}, stream)
            stream.write("\n")
    print(json.dumps({"status": report["status"], "exit": report["exit_code"], "errors": report["errors"]}), flush=True)
    return report["exit_code"]


if __name__ == "__main__":
    raise SystemExit(materialize())
