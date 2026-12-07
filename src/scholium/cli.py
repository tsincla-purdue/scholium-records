"""Command-line entry point."""

import argparse
from pathlib import Path
import sys

from .exports import citation_export, csv_export, json_export
from .institutional import ADAPTERS, institutional_bundle
from .model import InputError, load_profile
from .output import write_file
from .reporting import Window, annual_report
from .site import build_site

FORMATS = ("ris", "bibtex", "json", "csv", "annual-report", *ADAPTERS)


def arguments(argv):
    parser = argparse.ArgumentParser(prog="scholium", description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    for command, help_text in (
        ("validate", "check profile and records"),
        ("build", "generate a public static site"),
        ("export", "generate a citation, data, or reporting export"),
    ):
        sub = subcommands.add_parser(command, help=help_text)
        sub.add_argument("--profile", type=Path, required=True)
        if command != "validate":
            sub.add_argument("--out", type=Path, required=True)
        if command == "build":
            sub.add_argument("--base-path", default="", help="site deployment prefix, e.g. /scholium-records")
        if command == "export":
            sub.add_argument("--format", choices=FORMATS, required=True)
            sub.add_argument("--year", type=int)
            sub.add_argument("--start-date")
            sub.add_argument("--end-date")
            sub.add_argument("--include-private", action="store_true", help="local annual reports only")
    return parser.parse_args(argv)


def main(argv=None):
    args = arguments(argv)
    try:
        profile = load_profile(args.profile)
        if args.command == "validate":
            public = profile.select()
            print(f"Valid profile {profile.metadata['id']}: {len(profile.records)} record(s), {len(public.records)} public.")
            return 0
        source, target = args.profile.resolve(), args.out.resolve()
        if target.is_relative_to(source) or source.is_relative_to(target):
            raise InputError("--out must be outside the profile and its parent directories")
        if args.command == "build":
            build_site(profile, args.out, args.base_path)
            return 0
        reporting = args.format == "annual-report" or args.format in ADAPTERS
        if args.include_private and args.format != "annual-report":
            raise InputError("--include-private is available for local annual reports only")
        if reporting:
            window = Window.from_options(args.year, args.start_date, args.end_date)
        elif args.year is not None or args.start_date or args.end_date:
            raise InputError("reporting windows apply only to annual and institutional reports")
        if args.include_private:
            print("Warning: this local annual report can include private evidence. Do not publish it.", file=sys.stderr)
        selected = profile.select(include_private=args.include_private)
        if args.format in ADAPTERS:
            institutional_bundle(selected, window, args.format, args.out)
            return 0
        if args.format == "annual-report":
            text = annual_report(selected, window, include_private=args.include_private)
        elif args.format == "json":
            text = json_export(selected)
        elif args.format == "csv":
            text = csv_export(selected)
        else:
            text = citation_export(selected, args.format)
        write_file(args.out, text)
    except (OSError, ValueError) as exc:
        print(f"scholium: {exc}", file=sys.stderr)
        return 1
    return 0
