"""Deterministic transport fixture; never represents a real model evaluation."""
import json
import re
import sys
import time
from pathlib import Path

mode = sys.argv[1]
if "--help" in sys.argv:
    print("--ephemeral --output-schema --ignore-user-config --sandbox --safe-mode --tools --strict-mcp-config --json-schema --no-session-persistence --approval-mode --policy --output-format --extensions --prompt-file --no-subagents --disable-web-search --disallowed-tools --deny")
    raise SystemExit(0)
if "--prompt-file" in sys.argv:
    prompt = Path(sys.argv[sys.argv.index("--prompt-file") + 1]).read_text(encoding="utf-8")
else:
    prompt = sys.stdin.read()
artifact_hash = re.search(r'"enum": \["([0-9a-f]{64})"\]', prompt).group(1)
if mode == "timeout":
    time.sleep(10)
if mode == "overflow":
    print("x" * 600000)
    raise SystemExit(0)
if mode == "fail":
    print("An approval should never survive exit code 7")
    raise SystemExit(7)
if mode == "empty":
    raise SystemExit(0)
if mode == "narration":
    print("I will review this. APPROVED")
    raise SystemExit(0)
if mode.startswith("mutate="):
    Path(mode.split("=", 1)[1]).write_text("changed", encoding="utf-8")
verdict = {"changes": "CHANGES_REQUIRED", "insufficient": "INSUFFICIENT_EVIDENCE"}.get(mode, "APPROVED")
answer = {"artifact_hash": "0" * 64 if mode == "wrong_hash" else artifact_hash,
          "verdict": verdict, "summary": "Deterministic fixture result, not AI advice.",
          "findings": [], "limitations": []}
if mode == "changes":
    answer["findings"] = [{"severity": "high", "claim": "Test finding", "evidence": "fixture:1", "recommendation": "Verify the test finding"}]
if mode == "insufficient":
    answer["limitations"] = ["Missing runtime evidence"]
if "--output-last-message" in sys.argv:
    Path(sys.argv[sys.argv.index("--output-last-message") + 1]).write_text(json.dumps(answer), encoding="utf-8")
    print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 5}}))
elif "--safe-mode" in sys.argv:
    print(json.dumps({"structured_output": answer, "usage": {"input_tokens": 10}}))
elif "--approval-mode" in sys.argv:
    print(json.dumps({"response": json.dumps(answer)}))
else:
    print(json.dumps({"text": json.dumps(answer), "structuredOutput": answer,
                      "usage": {"input_tokens": 10}}))
