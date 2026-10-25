"""Export a canonical skill into this distribution; refuse linked targets."""
import argparse
from pathlib import Path
import shutil

parser = argparse.ArgumentParser()
parser.add_argument("--source", type=Path, required=True)
args = parser.parse_args()
source = args.source.resolve(strict=True)
if not (source / "SKILL.md").is_file():
    parser.error("Source needs SKILL.md")
target = Path(__file__).resolve().parents[1] / "skills" / "frontier-advisor"
for path in [target.parent, target, *target.rglob("*")] if target.exists() else [target.parent, target]:
    if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
        parser.error("Refusing a linked export target")
target.mkdir(parents=True, exist_ok=True)
for relative in ("SKILL.md", "references/platform-notes.md"):
    destination = target / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source / relative, destination)
print("Exported portable skill")
