"""Build the 18 menu, dialogue, subtitle and briefing resources for one edition."""
from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from settings import INPUTS

TOOLS = Path(__file__).resolve().parent


def build_text(
    trans: Path, dest: Path, edition: str, zopfli: Path, workers: int
) -> None:
    tools = TOOLS
    masters = INPUTS / "original"
    clean = masters / "mgspw"
    rep = dest / "reports"
    rep.mkdir(parents=True, exist_ok=True)
    c = dest / "components"
    src = clean / "JPN/disc0_rel"
    dat = src / "002aba34.DAT"
    key = src / "002aba34.KEY"
    z = ["--zopfli", zopfli]
    jk = ["--jpn-dat", dat, "--jpn-key", key]
    m = ["--manifest", trans / "olang.csv"]
    psp = ["--psp-text"] if edition == "psp" else []
    jobs = {
        "slot_olang": [
            tools / "Build-JpnSlotOlangFromManifest.py",
            "--dat",
            dat,
            "--key",
            key,
            *m,
            *z,
            "--output-root",
            c / "slot_olang",
        ],
        "ypk_gtt": [
            tools / "Build-JpnAllYpkGttRoundTrip.py",
            *jk,
            *psp,
            "--translations-dir",
            trans / "ypk_gtt",
            *z,
            "--output-dir",
            c / "ypk_gtt",
        ],
        "ohd": [
            tools / "Build-JpnOhdRoundTrip.py",
            *jk,
            "--translation",
            trans / "ohd/1E4C1146.csv",
            *z,
            "--output-dir",
            c / "ohd",
        ],
        "loose": [
            tools / "Build-JpnLooseOlangFromManifest.py",
            "--game-root",
            clean,
            *m,
            "--output-root",
            c / "loose/mgspw",
        ],
        "stagedat": [
            tools / "Build-JpnStageDatOlangFromManifest.py",
            "--stage",
            src / "009645fa.PDT",
            *m,
            "--output",
            c / "stagedat/009645fa.PDT",
        ],
        "briefing": [
            tools / "Build-BriefingDat.py",
            "--dat",
            src / "0076531d.DAT",
            *psp,
            "--production-dir",
            trans / "briefing",
            "--master",
            masters / "jpn_briefing_master.csv",
            "--output",
            c / "briefing/0076531d.DAT",
            "--report-dir",
            rep / "briefing",
        ],
        "unified": [
            tools / "Build-JpnUnifiedSlot.py",
            *jk,
            "--slot-olang-dat",
            c / "slot_olang/002aba34.DAT",
            "--ypk-gtt-dat",
            c / "ypk_gtt/002aba34.DAT",
            "--ohd-dat",
            c / "ohd/002aba34.DAT",
            *z,
            "--output-dir",
            c / "unified",
        ],
    }

    def execute(name: str) -> None:
        command = [sys.executable, "-B", "-X", "utf8", *jobs[name]]
        if name != "briefing":
            command.extend(["--report", rep / (name + ".json")])
        log = rep / (name + ".log")
        with log.open("wb") as out:
            result = subprocess.run(
                command, cwd=tools.parent.parent, stdout=out, stderr=subprocess.STDOUT
            )
        if result.returncode:
            raise RuntimeError(
                f"{edition} {name} failed. See {log}\n"
                + log.read_text(encoding="utf-8", errors="replace")[-1200:]
            )
        print(edition, name, "ready", flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for _ in pool.map(execute, (name for name in jobs if name != "unified")):
            pass
    execute("unified")


def text_resources(dest: Path) -> dict[str, Path]:
    c = dest / "components"
    loose = c / "loose/mgspw"
    files = {
        p.relative_to(loose.parent).as_posix(): p
        for p in (loose / "JPN/Text").glob("*.olang")
    }
    for part in (
        "unified/002aba34.DAT",
        "unified/002aba34.KEY",
        "stagedat/009645fa.PDT",
        "briefing/0076531d.DAT",
    ):
        files["mgspw/JPN/disc0_rel/" + Path(part).name] = c / part
    if len(files) != 18:
        raise ValueError(f"Expected 18 text resources under {c}, found {len(files)}")
    return files
