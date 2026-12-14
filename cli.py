"""Interfaz de línea de comandos de changelog-forge."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from . import __version__
from .core import ChangelogError, generate


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="changelog-forge",
        description="Genera un CHANGELOG.md a partir de commits convencionales.",
    )
    parser.add_argument(
        "-r", "--repo", type=Path, default=Path("."),
        help="ruta del repositorio git (por defecto: directorio actual)",
    )
    parser.add_argument(
        "-o", "--output", type=Path, default=Path("CHANGELOG.md"),
        help="archivo de salida (por defecto: CHANGELOG.md)",
    )
    parser.add_argument(
        "--from-tag", metavar="TAG", default=None,
        help="incluir solo los commits posteriores a este tag",
    )
    parser.add_argument(
        "-V", "--version", action="version", version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        path = generate(args.repo, args.output, args.from_tag)
    except ChangelogError as exc:
        print(f"changelog-forge: error: {exc}", file=sys.stderr)
        return 1
    print(f"Changelog escrito en {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
