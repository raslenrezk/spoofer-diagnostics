"""Command-line entry point."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from hwdiag import __version__
from hwdiag.reporting import render_html, render_json, render_text
from hwdiag.service import run_scan


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hwdiag",
        description="Read-only hardware and system diagnostics.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan = subparsers.add_parser("scan", help="Collect a read-only system inventory")
    scan.add_argument("--format", choices=("text", "json", "html"), default="text")
    scan.add_argument("--output", type=Path, help="Write the report to this file")
    return parser


def main() -> int:
    args = _parser().parse_args()
    if args.command == "scan":
        try:
            report = run_scan()
        except Exception as exc:
            print(f"Scan failed: {exc}", file=sys.stderr)
            return 1
        renderers = {"text": render_text, "json": render_json, "html": render_html}
        rendered = renderers[args.format](report)
        if args.output:
            try:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(rendered + "\n", encoding="utf-8")
            except OSError as exc:
                print(f"Error writing report: {exc}", file=sys.stderr)
                return 2
            print(f"Report saved to: {args.output}")
        else:
            print(rendered)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
