"""Generate the static Pages dashboard from a monitoring-data checkout."""

import argparse
from pathlib import Path

from civicdata_sentinel.dashboard import build


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--published-at", required=True)
    args = parser.parse_args()
    assets = Path(__file__).resolve().parents[1] / "dashboard"
    build(args.data, args.output, assets, args.revision, args.published_at)


if __name__ == "__main__":
    main()
