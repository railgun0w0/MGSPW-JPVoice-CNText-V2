"""One-time migration from an extracted private 218 input directory."""
from __future__ import annotations

import argparse
import shutil
from collections import defaultdict
from pathlib import Path

from settings import INPUTS, TRANSLATIONS
from translation.tables import READING, insert_readings, rows, write_table


def migrate(src):
    original = src / "SOL_RUBY_ORIGINAL"
    if INPUTS.exists() or TRANSLATIONS.exists():
        raise FileExistsError(
            "Import into a clean checkout without inputs/ or translations/."
        )
    sources, sol, psp, localized = {}, {}, {}, {}
    families = defaultdict(list)
    layout = INPUTS / "layout"
    for file in sorted(original.rglob("*.csv")):
        rel = file.relative_to(original)
        templates = []
        for row in rows(file):
            key = row["object_id"]
            jp = row.pop("jpn_text")
            raw = row.pop("cn_text")
            row.pop("jpn_utf8_bytes")
            row.pop("cn_utf8_bytes")
            templates.append(row)
            if key not in sources:
                families[key.split(":", 1)[0].lower()].append(key)
                sources[key] = jp
                sol[key] = READING.sub(r"<R=\1>", raw)
            if sources[key] != jp or insert_readings(key, jp, sol[key], {}) != raw:
                raise ValueError(f"{key}: conflicting original rows")
        write_table(layout / rel, templates[0].keys(), templates)
        for folder, texts in [("SOL_RUBY_LOCALIZED", localized), ("PSP_STANDARD", psp)]:
            for r in rows(src / folder / rel):
                key = r["object_id"]
                if (
                    sources[key] != r["jpn_text"]
                    or texts.setdefault(key, r["cn_text"]) != r["cn_text"]
                ):
                    raise ValueError(f"{key}: conflicting edition rows")

    overrides = {}
    for key, jp in sources.items():
        for i, ((_, a), (_, b)) in enumerate(
            zip(READING.findall(jp), READING.findall(localized[key])), 1
        ):
            if a != b:
                overrides[key, i] = b
        if insert_readings(key, jp, sol[key], overrides) != localized[key]:
            raise ValueError(f"{key}: Sol bodies differ")

    for family, keys in families.items():
        for group, field, content in [
            ("source", "jpn_text", sources),
            ("sol", "cn_text", sol),
            ("psp", "cn_text", psp),
        ]:
            write_table(
                TRANSLATIONS / group / (family + ".csv"),
                ["object_id", field, "notes"],
                ({"object_id": k, field: content[k], "notes": ""} for k in keys),
            )
    write_table(
        TRANSLATIONS / "ruby/localized.csv",
        ["object_id", "index", "reading"],
        (
            dict(object_id=k, index=i, reading=value)
            for (k, i), value in overrides.items()
        ),
    )
    shutil.copytree(src / "mgspw", INPUTS / "original/mgspw")
    shutil.copyfile(
        src / "jpn_briefing_master.csv", INPUTS / "original/jpn_briefing_master.csv"
    )
    (INPUTS / "fonts").mkdir()
    for name in ["font.otf", "OFL.txt"]:
        shutil.copyfile(src / name, INPUTS / "fonts" / name)
    print(f"Imported {len(sources)} objects, {len(overrides)} localized readings.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source", type=Path, help="Path to an extracted inputs_218 folder"
    )
    migrate(parser.parse_args().source)
