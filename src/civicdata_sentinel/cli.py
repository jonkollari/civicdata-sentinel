"""Command-line access to federal datasets and local integrity checks."""

import argparse
import json
import sqlite3
import sys
from dataclasses import asdict
from pathlib import Path

from .audit import create_audit_record
from .changes import compare_snapshots
from .fingerprint import digest_file
from .history import SnapshotStore
from .integrity import assess_metadata
from .monitor import assess_resources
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
    verify = commands.add_parser("verify", help="Probe resource availability and score dataset")
    verify.add_argument("identifier")
    snapshot = commands.add_parser("snapshot", help="Record metadata and report changes")
    snapshot.add_argument("identifier")
    snapshot.add_argument("--db", type=Path, required=True)
    history = commands.add_parser("history", help="Read stored observations without network access")
    history.add_argument("identifier")
    history.add_argument("--provider", required=True)
    history.add_argument("--db", type=Path, required=True)
    history.add_argument("--limit", type=int, default=20)
    audit = commands.add_parser("audit", help="Create tamper-evident metadata audit JSON")
    audit.add_argument("identifier")
    file_cmd = commands.add_parser("hash", help="SHA-256 fingerprint a local file")
    file_cmd.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "hash":
            result = {"path": str(args.path), "sha256": digest_file(args.path)}
        elif args.command == "history":
            result = [asdict(s) for s in SnapshotStore(args.db).history(
                args.provider, args.identifier, limit=args.limit,
            )]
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
                elif args.command == "verify":
                    result = assess_resources(dataset)
                elif args.command == "snapshot":
                    store = SnapshotStore(args.db)
                    previous = store.latest(dataset.provider, dataset.identifier)
                    current = store.record(dataset)
                    result = {"snapshot": asdict(current), "changes": (
                        asdict(compare_snapshots(previous, current)) if previous else None
                    )}
                else:
                    result = create_audit_record(dataset).to_dict()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (ProviderError, ValueError, OSError, sqlite3.Error) as exc:
        print(f"civicdata: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
