import argparse
import json
from pathlib import Path

from .core import readiness, verify


def load(filename):
    with Path(filename).open("rb") as handle:
        raw = handle.read(65537)
    if len(raw) > 65536:
        raise ValueError("input too large")
    return json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description="Offline kernel-maintenance evidence gate; no apply mode")
    parser.add_argument("phase", choices=("preflight", "verify"))
    parser.add_argument("--plan", required=True)
    parser.add_argument("--before", required=True)
    parser.add_argument("--after")
    args = parser.parse_args()
    try:
        if (args.phase == "verify") != bool(args.after):
            raise ValueError("after evidence is required only for verify")
        change, before = load(args.plan), load(args.before)
        result = verify(change, before, load(args.after)) if args.after else readiness(change, before)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 1 if result["blocking_reasons"] else 0
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        parser.exit(2, "invalid evidence, schema or unreadable input\n")


if __name__ == "__main__":
    raise SystemExit(main())
