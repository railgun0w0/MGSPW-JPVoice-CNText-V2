"""Build complete 218 releases from original resources and the final text tables."""
from __future__ import annotations

import argparse
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from release218.sources import EDITIONS, RELEASE, prepare
from release218.text import build_text

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archive",
        type=Path,
        help="Import inputs once from a private REBUILD_218.zip into an empty directory.",
    )
    parser.add_argument("--inputs", type=Path, default=ROOT / "build/inputs_218")
    parser.add_argument("--output", type=Path, default=ROOT / "build/rebuilt_218")
    parser.add_argument(
        "--edition",
        action="append",
        choices=EDITIONS,
        help="Repeat to select multiple editions. Default is all three.",
    )
    parser.add_argument(
        "--step",
        choices=("prepare", "text", "fonts", "package", "all"),
        default="all",
        help="Run a single stage or the entire build.",
    )
    parser.add_argument("--zopfli", type=Path, default=shutil.which("zopfli"))
    parser.add_argument(
        "--workers",
        type=int,
        default=2,
        help="Number of parallel text jobs per edition.",
    )
    parser.add_argument(
        "--parallel", type=int, default=1, help="Number of simultaneous editions."
    )
    args = parser.parse_args()
    inputs, output = args.inputs.resolve(), args.output.resolve()
    editions = list(dict.fromkeys(args.edition or EDITIONS))
    if args.archive:
        prepare(args.archive, inputs)
    if args.step == "prepare":
        if not args.archive:
            parser.error("Pass --archive to prepare the inputs.")
        return
    if args.step in ("all", "text") and not args.zopfli:
        parser.error("Specify --zopfli or add zopfli to PATH.")

    def build(edition: str) -> None:
        dest = output / edition
        dest.mkdir(parents=True, exist_ok=True)
        if args.step in ("all", "text"):
            build_text(inputs, dest, edition, args.zopfli.resolve(), args.workers)
        if args.step in ("all", "fonts"):
            from release218.fonts import build_fonts

            build_fonts(inputs, dest, edition)
        if args.step in ("all", "package"):
            from release218.package import package

            result = package(inputs, dest, edition, output / "完整补丁")
            (dest / "package.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            print(edition, result["name"], result["sha256"], flush=True)

    print("Release", RELEASE, args.step, ", ".join(editions), flush=True)
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        for _ in pool.map(build, editions):
            pass


if __name__ == "__main__":
    main()
