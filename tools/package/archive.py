"""Write deterministic, standalone release ZIPs."""
from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo, ZIP_STORED, ZIP_DEFLATED

from settings import INPUTS, CONFIG, FONT, EDITIONS, RELEASE
from resources.text import text_resources
from fonts.atlas import SPEC


def digest(file):
    h = hashlib.sha256()
    for buf in iter(lambda: file.read(4 * 1024 * 1024), b""):
        h.update(buf)
    return h.hexdigest()


def filehash(path):
    with path.open("rb") as f:
        return digest(f)


def member(path):
    stamp = date.fromisoformat(RELEASE["date"])
    i = ZipInfo(path, (stamp.year, stamp.month, stamp.day, 0, 0, 0))
    i.create_system = 0
    i.external_attr = 0x20
    # JPN and FONT game assets are already packed. Avoid expanding them again.
    i.compress_type = ZIP_STORED if path.startswith("mgspw/") else ZIP_DEFLATED
    return i


def instructions(edition: str) -> bytes:
    note = (CONFIG / "packaging/install.txt").read_text(encoding="utf-8")
    return (
        note.format(
            version=RELEASE["version"], family=FONT["family"], **EDITIONS[edition]
        )
        .replace("\n", "\r\n")
        .encode("utf-8-sig")
    )


def filename(edition):
    return RELEASE["filename"].format(
        version=RELEASE["version"], label=EDITIONS[edition]["label"]
    )


def write_manifest(output, results):
    hashes = {r["name"]: r["sha256"] for r in results}
    lines = []
    for edition in EDITIONS:
        name = filename(edition)
        if (output / name).is_file():
            checksum = hashes.get(name) or filehash(output / name)
            lines.append(f"{checksum}  {name}\n")
    (output / "SHA256SUMS.txt").write_bytes("".join(lines).encode("utf-8"))


def package(dest: Path, edition: str, output: Path) -> dict:
    files = text_resources(dest)
    files.update({"mgspw/FONT/" + name: dest / "fonts" / name for name in SPEC})
    output.mkdir(parents=True, exist_ok=True)
    target = output / filename(edition)
    resources = {}
    with NamedTemporaryFile(dir=output, suffix=".part", delete=False) as f:
        temp = Path(f.name)
    try:
        with ZipFile(temp, "w") as z:
            for name, file in sorted(files.items()):
                h = hashlib.sha256()
                with file.open("rb") as src, z.open(member(name), "w") as dst:
                    for chunk in iter(lambda: src.read(4 * 1024 * 1024), b""):
                        h.update(chunk)
                        dst.write(chunk)
                resources[name] = h.hexdigest()
            checksums = "".join(
                f"{value}  {name}\n" for name, value in resources.items()
            )
            z.writestr(member("安装说明.txt"), instructions(edition))
            z.writestr(member("SHA256SUMS.txt"), checksums.encode("utf-8"))
            z.writestr(member("OFL.txt"), (INPUTS / "fonts/OFL.txt").read_bytes())
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    return {
        "name": target.name,
        "bytes": target.stat().st_size,
        "sha256": filehash(target),
        "resources": resources,
    }
