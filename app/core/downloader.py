"""Téléchargement du BaseSystem macOS Tahoe via macrecovery.py.

Ce module appelle le script officiel macrecovery.py (fourni par
OpenCorePkg/Acidanthera) en sous-processus. Il contacte directement
osrecovery.apple.com — connexion réseau réelle vers les serveurs
Apple, pas de simulation.

Board ID : voir TAHOE_BOARD_ID ci-dessous, à confirmer/mettre à jour
selon la doc Dortania/communauté au moment de l'usage (la liste des
Mac encore éligibles à la dernière version macOS évolue).
"""
from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

# MacPro7,1 (Mac Pro 2019) — c'est le RECENT_MAC codé en dur dans le
# macrecovery.py officiel d'acidanthera/OpenCorePkg depuis le commit
# "Switch RECENT_MAC model to MacPro7,1", jamais changé depuis. C'est
# la valeur de référence utilisée par la communauté pour -os latest,
# quelle que soit la version macOS servie (Tahoe compris).
TAHOE_BOARD_ID = "Mac-27AD2F918AE68F61"
MLB_ZERO = "00000000000000000"

MACRECOVERY_PY = (
    Path(__file__).resolve().parents[2]
    / ".."
    / "efi-build"
    / "extracted"
    / "OpenCore-1.0.8-RELEASE"
    / "Utilities"
    / "macrecovery"
    / "macrecovery.py"
).resolve()

ProgressCallback = Callable[[str], None]


class DownloadError(RuntimeError):
    pass


def download_basesystem(
    outdir: Path,
    board_id: str = TAHOE_BOARD_ID,
    mlb: str = MLB_ZERO,
    on_progress: ProgressCallback | None = None,
) -> Path:
    """Lance macrecovery.py download et retourne le dossier de sortie.

    Exécute un vrai sous-processus réseau vers osrecovery.apple.com.
    Chaque ligne de stdout est transmise à on_progress si fourni.
    """
    if not MACRECOVERY_PY.exists():
        raise DownloadError(f"macrecovery.py introuvable à {MACRECOVERY_PY}")

    outdir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        str(MACRECOVERY_PY),
        "download",
        "-b", board_id,
        "-m", mlb,
        "-os", "latest",
        "-o", str(outdir),
    ]

    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    assert process.stdout is not None
    for line in process.stdout:
        line = line.rstrip("\n")
        if on_progress:
            on_progress(line)

    returncode = process.wait()
    if returncode != 0:
        raise DownloadError(f"macrecovery.py a échoué (code {returncode})")

    return outdir
