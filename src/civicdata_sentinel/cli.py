"""Command-line access to federal datasets and local integrity checks."""

import argparse
import json
import sys
from pathlib import Path

from .audit import create_audit_record
from .fingerprint import digest_file
from .integrity import assess_metadata
from .providers import FederalCanadaProvider, ProviderError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="civicdata", description="Canadian open-data catalogue and integrity tools")
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("search", help="Search federal catalogue")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=10)
    detail = commands.add_parser("inspect", help="Inspect federal dataset metadata")
    detail.add_argument("identifier")
    check = commands.add_parser("assess", help="Score metadata quality for federal dataset")
    check.add_argument("identifier")
    audit = commands.add_parser("audit", help="Create tamper-evident metadata audit JSON")
    audit.add_argument("identifier")
    file_cmd = commands.add_parser("hash", help="SHA-256 fingerprint a local file")
    file_cmd.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "hash":
            result = {"path": str(args.path), "sha256": digest_file(args.path)}
        else:
            provider = FederalCanadaProvider()
            if args.command == "search":
                result = [d.to_dict() for d in provider.search(args.query, limit=args.limit)]
            else:
                dataset = provider.get_dataset(args.identifier)
                if args.command == "inspect":
                    result = dataset.to_dict()
                elif args.command == "assess":
                    result = {"dataset_id": dataset.identifier, **assess_metadata(dataset).to_dict()}
                else:
                    result = create_audit_record(dataset).to_dict()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (ProviderError, ValueError, OSError) as exc:
        print(f"civicdata: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
