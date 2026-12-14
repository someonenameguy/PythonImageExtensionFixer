from __future__ import annotations

import sys
from argparse import ArgumentParser
from pathlib import Path
from typing import Optional, Sequence

from folder_fixer import FileRename, fix_folders_images_extensions


def build_parser() -> ArgumentParser:
    parser = ArgumentParser(
        prog="Image extensions fixer",
        description="Fixes images extensions in folders",
    )
    parser.add_argument(
        "--folders", "-f",
        action="store",
        dest="folders",
        type=Path,
        required=True,
        nargs="+",
        help="List folders that you want to fix images extensions of",
    )
    parser.add_argument(
        "--dry", "-d", "-dry",
        action="store_true",
        dest="dry_run",
        required=False,
        default=False,
        help="Runs program without renaming files on disk to see if everything is fine",
    )
    parser.add_argument(
        "--recursive", "-r",
        action="store_true",
        dest="recursive",
        default=False,
        help="Recursively scan subfolders",
    )
    parser.add_argument(
        "--strict", "-s",
        action="store_true",
        dest="strict",
        default=False,
        help="Enforce exact lowercase canonical extensions (e.g., rename .jpg -> .jpeg, .PNG -> .png)",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    total_edits = 0
    all_renames: list[FileRename] = []
    all_skipped: list[Path] = []

    for path in args.folders:
        try:
            edits = fix_folders_images_extensions(
                path,
                dry=args.dry_run,
                recursive=args.recursive,
                ignore_case=not args.strict,
                allow_equivalent=not args.strict,
            )
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        total_edits += edits.number_of_edits
        all_renames.extend(edits.renames)
        all_skipped.extend(edits.skipped_files)

    print(f"Total files edited: {total_edits}")

    if all_renames and args.dry_run:
        print("Planned edits:")
        for rename in all_renames:
            print(f"  {rename.source} -> {rename.destination}")

    if all_skipped:
        print("Skipped (target already exists or error):", *all_skipped, sep="\n  ")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
