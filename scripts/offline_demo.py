"""Demonstrate orchestration with simulated CLIs, no model calls or credentials."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from frontier_advisor.core import consult

result = consult(root, root / "examples/brief.md", ["examples/shipping.py"],
                 ["codex", "claude"], root / ".frontier-advisor", config={"executables": {
                     "codex": [sys.executable, str(root / "tests/fake_cli.py"), "fail"],
                     "claude": [sys.executable, str(root / "tests/fake_cli.py"), "changes"],
                 }})
print("SIMULATION ONLY: failed first provider, successful fallback with a finding.")
print(json.dumps(result, indent=2))
