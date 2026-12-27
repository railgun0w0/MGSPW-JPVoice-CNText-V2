"""Build standalone MGSPW localization packages from the project's editable tables."""
from __future__ import annotations

import argparse
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from settings import ROOT, EDITIONS, RELEASE, INPUTS, TRANSLATIONS
from resources.text import build_text
from translation.tables import compile_text, resolve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--edition",
        action="append",
        choices=EDITIONS,
        help="Repeat for multiple editions. Defaults to all.",
    )
    parser.add_argument("--parallel", type=int, default=1, help="Simultaneous editions")
    parser.add_argument("--workers", type=int, default=2, help="Text jobs per edition")
    parser.add_argument("--zopfli", type=Path, default=shutil.which("zopfli"))
    parser.add_argument(
        "--step", choices=("all", "tables", "text", "fonts", "package"), default="all"
    )
    args = parser.parse_args()
    selected = list(dict.fromkeys(args.edition or EDITIONS))
    if not (TRANSLATIONS / "source").is_dir() or not (INPUTS / "original").is_dir():
        parser.error("Missing private inputs. See docs/BUILD.md.")
    if args.step in ("all", "text") and not args.zopfli:
        parser.error("Add zopfli to PATH or specify --zopfli.")
    version = RELEASE["version"]
    dist = ROOT / "dist" / version
    print("Building", version, *selected, flush=True)

    def build(name):
        cfg = EDITIONS[name]
        dest = ROOT / "build" / name
        dest.mkdir(parents=True, exist_ok=True)
        tables = dest / "tables"
        if args.step in ("all", "text", "tables"):
            targets = compile_text(cfg, tables)
            print(name, len(targets), "objects", flush=True)
        if args.step in ("all", "text"):
            build_text(tables, dest, name, args.zopfli.resolve(), args.workers)
        if args.step in ("all", "fonts"):
            from fonts.atlas import build_fonts

            if args.step == "fonts":
                _, targets = resolve(cfg)
            build_fonts(targets, dest, name)
        if args.step in ("all", "package"):
            from package.archive import package

            result = package(dest, name, dist)
            (dest / "package.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            print(result["name"], result["sha256"], flush=True)
            return result

    with ThreadPoolExecutor(max_workers=args.parallel) as workers:
        results = list(workers.map(build, selected))
    if args.step in ("all", "package"):
        from package.archive import write_manifest

        write_manifest(dist, results)


if __name__ == "__main__":
    main()
