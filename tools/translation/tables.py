"""Compile object-based drafts into per-occurrence resource tables."""
from __future__ import annotations

import csv
import re
from pathlib import Path

from settings import INPUTS, TRANSLATIONS

READING = re.compile(r"<R=([^,<>]+),([^<>]+)>")
ANCHOR = re.compile(r"<R=([^,<>]+)>")
TEXT_COLUMNS = (
    "object_id",
    "file_id",
    "jpn_text",
    "cn_text",
    "jpn_utf8_bytes",
    "cn_utf8_bytes",
)


def rows(file: Path):
    with file.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def write_table(file: Path, columns, records):
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records)


def by_id(group, column):
    result = {}
    for file in sorted((TRANSLATIONS / group).glob("*.csv")):
        for row in rows(file):
            key = row["object_id"]
            if key in result:
                raise ValueError(f"Duplicate object {key} in {file}")
            result[key] = row[column]
    return result


def insert_readings(key, source, body, overrides):
    """Assign readings to the translated words in source order, numbered from one."""
    readings = READING.findall(source)
    if not readings and "<R=" not in body:
        return body
    if len(readings) != body.count("<R=") or len(readings) != len(ANCHOR.findall(body)):
        raise ValueError(f"{key}: keep one <R=word> per original ruby annotation")
    it = iter(enumerate(readings, 1))

    def replace(match):
        index, (_, original) = next(it)
        return f"<R={match[1]},{overrides.get((key,index), original)}>"

    return ANCHOR.sub(replace, body)


def resolve(edition):
    sources = by_id("source", "jpn_text")
    targets = by_id(edition["body"], "cn_text")
    if targets.keys() != sources.keys():
        raise ValueError(
            f"Missing/extra object: {next(iter(targets.keys() ^ sources.keys()))}"
        )
    if edition["ruby"] != "embedded":
        overrides = {}
        if edition["ruby"] == "localized":
            for r in rows(TRANSLATIONS / "ruby/localized.csv"):
                key = r["object_id"]
                index = int(r["index"])
                if (key, index) in overrides or not 1 <= index <= len(
                    READING.findall(sources[key])
                ):
                    raise ValueError(f"Unknown or duplicate annotation: {key} #{index}")
                overrides[key, index] = r["reading"]
        targets = {
            k: insert_readings(k, sources[k], t, overrides) for k, t in targets.items()
        }
    return sources, targets


def expand_table(file, out, sources, targets):
    with file.open(encoding="utf-8-sig", newline="") as source:
        table = csv.DictReader(source)
        columns = [
            *TEXT_COLUMNS,
            *(k for k in table.fieldnames if k not in TEXT_COLUMNS),
        ]

        def expand():
            for row in table:
                key = row["object_id"]
                jp, cn = sources[key], targets[key]
                yield dict(
                    row,
                    jpn_text=jp,
                    cn_text=cn,
                    jpn_utf8_bytes=len(jp.encode()),
                    cn_utf8_bytes=len(cn.encode()),
                )

        write_table(out, columns, expand())


def compile_text(edition, output: Path):
    sources, targets = resolve(edition)
    layout = INPUTS / "layout"
    for f in sorted(layout.rglob("*.csv")):
        expand_table(f, output / f.relative_to(layout), sources, targets)
    return targets
