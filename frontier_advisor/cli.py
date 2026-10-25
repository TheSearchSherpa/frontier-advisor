import argparse
import json
from pathlib import Path
import sys
from .core import consult, doctor, PROFILES
from .providers import PROVIDERS


def positive(value):
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description="Ask an installed AI CLI for a bounded second opinion.")
    parser.add_argument("--config", type=Path, help="Explicit trusted JSON configuration; never loaded from a repo automatically")
    sub = parser.add_subparsers(dest="action", required=True)
    check = sub.add_parser("doctor", help="Check installed command flags without calling a model")
    check.add_argument("--provider", action="append", choices=PROVIDERS)
    for action in ("consult", "council"):
        p = sub.add_parser(action)
        p.add_argument("--root", type=Path, default=Path.cwd())
        p.add_argument("--brief", type=Path, required=True)
        p.add_argument("--file", action="append", default=[], help="Explicit UTF-8 evidence file, relative to root; repeatable")
        p.add_argument("--provider", action="append", choices=PROVIDERS, required=True,
                       help="First provider plus ordered fallbacks for consult; independent members for council")
        p.add_argument("--profile", choices=PROFILES, default="code")
        p.add_argument("--runs", type=Path, default=Path(".frontier-advisor"))
        p.add_argument("--timeout", type=positive, default=120)
        p.add_argument("--deadline", type=positive, default=240)
        p.add_argument("--max-calls", type=positive, default=2)
        p.add_argument("--max-rounds", type=positive, default=2)
        p.add_argument("--follow-up", type=Path, help="Previous result.json; preserves the chain's round limit")
        p.add_argument("--max-context-bytes", type=positive, default=32768)
        p.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        config = json.loads(args.config.read_text(encoding="utf-8-sig")) if args.config else {}
        if not isinstance(config, dict) or set(config) - {"executables", "models"}:
            raise ValueError("Config accepts only executables and models objects")
        for key in ("executables", "models"):
            if not isinstance(config.get(key, {}), dict) or set(config.get(key, {})) - set(PROVIDERS):
                raise ValueError(f"Invalid {key} provider map")
        if any(not isinstance(v, str) or not v.strip() for v in config.get("models", {}).values()):
            raise ValueError("Models must be nonempty strings")
        if args.action == "doctor":
            result = doctor(args.provider or PROVIDERS, config)
            print(json.dumps(result, indent=2))
            return 0 if all(x["status"] == "compatible_help" for x in result["checks"]) else 3
        result = consult(args.root, args.brief, args.file, args.provider, args.runs,
                         profile=args.profile, mode=args.action, config=config,
                         timeout=args.timeout, deadline=args.deadline, max_calls=args.max_calls,
                         max_bytes=args.max_context_bytes, dry_run=args.dry_run,
                         follow_up=args.follow_up, max_rounds=args.max_rounds)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return {"APPROVED": 0, "DRY_RUN": 0, "CHANGES_REQUIRED": 2}.get(result["status"], 3)
    except (ValueError, OSError, UnicodeError) as exc:
        print(json.dumps({"status": "CONFIGURATION_ERROR", "error": str(exc)}), file=sys.stderr)
        return 4
    except KeyboardInterrupt:
        print('{"status":"CANCELLED"}', file=sys.stderr)
        return 130
