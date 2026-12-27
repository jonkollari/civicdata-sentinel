"""Export live catalogue candidates for review before monitoring."""

import argparse
import json
from pathlib import Path

from civicdata_sentinel.discovery import discover


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--per-topic", type=int, default=2)
    args = parser.parse_args()
    report = discover(per_topic=args.per_topic)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return int(bool(report["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
