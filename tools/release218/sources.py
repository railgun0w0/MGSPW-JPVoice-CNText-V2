"""Import only the editable inputs of the private 218 snapshot."""
from __future__ import annotations

import ast
import json
import shutil
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

RELEASE = 218
EDITIONS = {
    "SOL_RUBY_ORIGINAL": "Sol日文原注释版",
    "SOL_RUBY_LOCALIZED": "Sol转换注释版",
    "PSP_STANDARD": "PSP文本精修版",
}


def install_notes(saved: ZipFile, target: Path) -> None:
    """218 stored the installation template inside its packer. Read it as data."""
    source = saved.read("JPVoice_CNText_V2/tools/round218/complete.py").decode(
        "utf-8-sig"
    )
    fields = {"LAB": EDITIONS}
    for node in ast.parse(source).body:
        if (
            isinstance(node, ast.Assign)
            and getattr(node.targets[0], "id", "") == "DESC"
        ):
            fields["DESC"] = ast.literal_eval(node.value)
        if isinstance(node, ast.FunctionDef) and node.name == "instructions":
            template = next(
                item for item in ast.walk(node) if isinstance(item, ast.JoinedStr)
            )
            break
    else:
        raise ValueError("Missing 218 installation template")
    for edition in EDITIONS:
        note = "".join(
            part.value
            if isinstance(part, ast.Constant)
            else fields[part.value.value.id][edition]
            for part in template.values
        )
        with (target / edition / "install.txt").open("xb") as f:
            f.write(note.replace("\n", "\r\n").encode("utf-8-sig"))


def prepare(archive: Path, target: Path) -> None:
    """Keep upstream binaries, earlier fonts and generated packages out of the build."""
    project = "JPVoice_CNText_V2/"
    clean = project + "build/release_216_20261123/clean_inputs/mgspw/"
    tables = project + "build/polishing_217/delivery/builds/"
    master = "jpn_briefing_master.csv"
    support = {
        project + "work/luna_translation_templates/reference_masters/" + master: master,
        "support/Noto Sans SC Bold (TrueType).otf": "font.otf",
        "support/OFL.txt": "OFL.txt",
    }
    with ZipFile(archive) as saved:

        def copy(name: str, path: Path) -> None:
            if not target.resolve() in path.resolve().parents:
                raise ValueError(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            with saved.open(name) as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)

        for name, filename in support.items():
            copy(name, target / filename)
        for name in saved.namelist():
            if name.startswith(clean) and name.lower().endswith(
                (".xpr", ".olang", ".dat", ".pdt", ".key")
            ):
                copy(name, target / "mgspw" / PurePosixPath(name[len(clean) :]))
        for edition in EDITIONS:
            prefix = tables + edition + "/"
            for name in saved.namelist():
                if name.startswith(prefix + "inputs/") and name.endswith(".csv"):
                    copy(
                        name,
                        target
                        / edition
                        / PurePosixPath(name[len(prefix + "inputs/") :]),
                    )
            # Object IDs select small-font scenes. Glyph sets are computed anew from the CSVs.
            scopes = json.loads(saved.read(prefix + "dynamic/CHARSET.json"))["scopes"]
            with (target / edition / "scopes.json").open("x", encoding="utf-8") as f:
                json.dump(scopes, f, indent=2)
        install_notes(saved, target)
