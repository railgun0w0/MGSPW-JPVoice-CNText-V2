"""Write complete standalone ZIPs in the same order and format as the archived 218 release."""
from __future__ import annotations

import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo, ZIP_STORED, ZIP_DEFLATED

from .sources import EDITIONS, RELEASE
from .text import text_resources
from .fonts import SPEC


def digest(file):
    h = hashlib.sha256()
    for buf in iter(lambda: file.read(4 * 1024 * 1024), b""):
        h.update(buf)
    return h.hexdigest()


def filehash(path):
    with path.open("rb") as f:
        return digest(f)


def member(path):
    i = ZipInfo(path, (2026, 12, 27, 0, 0, 0))
    i.create_system = 0
    i.external_attr = 0x20
    # JPN and FONT game assets are already packed. Avoid expanding them again.
    i.compress_type = ZIP_STORED if path.startswith("mgspw/") else ZIP_DEFLATED
    return i


def package(inputs: Path, dest: Path, edition: str, output: Path) -> dict:
    files = text_resources(dest)
    files.update({"mgspw/FONT/" + name: dest / "fonts" / name for name in SPEC})
    output.mkdir(parents=True, exist_ok=True)
    target = output / f"和平行者_{RELEASE}_{EDITIONS[edition]}_完整补丁.zip"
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
            z.writestr(
                member("安装说明.txt"), (inputs / edition / "install.txt").read_bytes()
            )
            z.writestr(member("SHA256SUMS.txt"), checksums.encode("utf-8"))
            z.writestr(member("OFL.txt"), (inputs / "OFL.txt").read_bytes())
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    return {
        "name": target.name,
        "bytes": target.stat().st_size,
        "sha256": filehash(target),
        "resources": resources,
    }
