"""Retain one native offline governance run; never refresh or repair subjects."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKET = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--label", choices=("final", "handoff"), default="final")
args = parser.parse_args()
prefix = "governance-" + args.label
names = (prefix + ".json", prefix + ".stderr.txt", prefix + "-run.json")
assert not any((PACKET / name).exists() for name in names), "Keep previous run evidence"
command = [sys.executable, "-B", "scripts/check_agent_state.py", "--json"]
started = datetime.now(timezone.utc).isoformat()
clock = time.monotonic()
result = subprocess.run(command, cwd=ROOT, capture_output=True,
                        env=dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1"))
outputs = {}
for name, raw in zip(names[:2], (result.stdout, result.stderr), strict=True):
    with (PACKET / name).open("xb") as stream:
        stream.write(raw)
    outputs[name] = {"sha256": hashlib.sha256(raw).hexdigest(), "size": len(raw)}
record = {"command": command, "started_utc": started,
          "finished_utc": datetime.now(timezone.utc).isoformat(),
          "elapsed_seconds": round(time.monotonic() - clock, 3),
          "exit_code": result.returncode, "outputs": outputs}
with (PACKET / names[2]).open("x", encoding="utf-8") as stream:
    stream.write(json.dumps(record, indent=2) + "\n")
print(json.dumps(record, indent=2))
raise SystemExit(result.returncode)
