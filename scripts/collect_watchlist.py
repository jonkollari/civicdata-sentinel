"""Run a bounded metadata collection against a JSON watchlist."""

import argparse
import json
from pathlib import Path

from civicdata_sentinel.collection import collect
from civicdata_sentinel.history import SnapshotStore


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--watchlist", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verify", action="store_true", help="Probe listed resource URLs")
    args = parser.parse_args()
    identifiers = json.loads(args.watchlist.read_text(encoding="utf-8"))
    if not isinstance(identifiers, list) or not all(isinstance(i, str) for i in identifiers):
        parser.error("Watchlist must be a JSON array of strings")
    report = collect(SnapshotStore(args.db), identifiers, verify=args.verify)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return int(bool(report["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
