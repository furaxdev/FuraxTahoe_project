"""Download the macOS Tahoe BaseSystem via macrecovery.py.

This module calls the official macrecovery.py script (provided by
OpenCorePkg/Acidanthera) as a subprocess. It connects directly to
osrecovery.apple.com. It's a real network connection to Apple's
servers, no simulation.

Board ID: see TAHOE_BOARD_ID below, confirm/update against
Dortania/community docs at usage time (the list of Macs still
eligible for the latest macOS version evolves).
"""
from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

# MacPro7,1 (2019 Mac Pro). This is the RECENT_MAC hardcoded in the
# official acidanthera/OpenCorePkg macrecovery.py since the commit
# "Switch RECENT_MAC model to MacPro7,1", never changed since. It's
# the reference value used by the community for -os latest,
# whatever macOS version is actually served (Tahoe included).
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
    """Runs macrecovery.py download and returns the output directory.

    Executes a real network subprocess against osrecovery.apple.com.
    Each stdout line is forwarded to on_progress if provided.
    """
    if not MACRECOVERY_PY.exists():
        raise DownloadError(f"macrecovery.py not found at {MACRECOVERY_PY}")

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
        raise DownloadError(f"macrecovery.py failed (exit code {returncode})")

    return outdir
