"""Generate a dashboard-ready historical summary from local monitoring files."""

import argparse
import json
from pathlib import Path

from civicdata_sentinel.reporting import summarize


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--latest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    latest = json.loads(args.latest.read_text(encoding="utf-8"))
    report = summarize(args.db, latest)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
