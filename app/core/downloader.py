"""Download the macOS Tahoe BaseSystem via macrecovery.py.

This module calls the vendored macrecovery.py script (official tool
from OpenCorePkg/Acidanthera) as a subprocess. It connects directly to
osrecovery.apple.com. It's a real network connection to Apple's
servers, no simulation.

Board ID: see TAHOE_BOARD_ID below, confirm/update against
Dortania/community docs at usage time (the list of Macs still
eligible for the latest macOS version evolves).
"""
from __future__ import annotations

import os
import re
import selectors
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

# MacPro7,1 (2019 Mac Pro). This is the RECENT_MAC hardcoded in the
# official acidanthera/OpenCorePkg macrecovery.py since the commit
# "Switch RECENT_MAC model to MacPro7,1", never changed since. It's
# the reference value used by the community for -os latest,
# whatever macOS version is actually served (Tahoe included).
TAHOE_BOARD_ID = "Mac-27AD2F918AE68F61"
MLB_ZERO = "00000000000000000"

MACRECOVERY_PY = Path(__file__).resolve().parents[1] / "vendor" / "macrecovery.py"

# Matches lines like "123.0/916.0 MB |====    | 13.4% downloaded"
_PROGRESS_RE = re.compile(
    r"([\d.]+)/([\d.]+)\s*MB.*?([\d.]+)%\s*downloaded"
)
_SAVING_RE = re.compile(r"Saving (.+) to (.+)\.\.\.")


@dataclass
class DownloadProgress:
    status: str                       # free-text status line
    current_file: str | None = None   # e.g. "BaseSystem.dmg"
    downloaded_mb: float | None = None
    total_mb: float | None = None
    percent: float | None = None


ProgressCallback = Callable[[DownloadProgress], None]


class DownloadError(RuntimeError):
    pass


# If no output arrives for this long, assume the connection stalled
# (a silent hang, not an error macrecovery.py would ever report on
# its own) and kill the subprocess instead of blocking forever.
STALL_TIMEOUT_SECONDS = 60


def download_basesystem(
    outdir: Path,
    board_id: str = TAHOE_BOARD_ID,
    mlb: str = MLB_ZERO,
    on_progress: ProgressCallback | None = None,
) -> Path:
    """Runs macrecovery.py download and returns the output directory.

    Executes a real network subprocess against osrecovery.apple.com.
    Each parsed progress update is forwarded to on_progress if provided.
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

    # Binary mode, unbuffered: select() on a Python text stream doesn't
    # reliably guarantee that a subsequent .read(n) won't block (its
    # internal buffering can still wait for more data). Reading the raw
    # fd with os.read() after select() actually respects the timeout.
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=0,
    )

    assert process.stdout is not None
    fd = process.stdout.fileno()
    sel = selectors.DefaultSelector()
    sel.register(fd, selectors.EVENT_READ)

    current_file = None
    buf = ""
    try:
        while True:
            events = sel.select(timeout=STALL_TIMEOUT_SECONDS)
            if not events:
                process.kill()
                process.wait()
                raise DownloadError(
                    f"No response from the server for over {STALL_TIMEOUT_SECONDS}s, "
                    f"the connection appears to have stalled."
                )

            raw_chunk = os.read(fd, 4096)
            if not raw_chunk:
                break
            chunk = raw_chunk.decode("utf-8", errors="replace")
            buf += chunk
            *complete, buf = re.split(r"(?<=[\r\n])", buf) if buf else ([], "")
            for raw_line in complete:
                line = raw_line.strip("\r\n")
                if not line:
                    continue

                saving_match = _SAVING_RE.search(line)
                if saving_match:
                    current_file = Path(saving_match.group(2)).name or saving_match.group(1)

                progress_match = _PROGRESS_RE.search(line)
                if progress_match and on_progress:
                    downloaded, total, percent = progress_match.groups()
                    on_progress(
                        DownloadProgress(
                            status=line,
                            current_file=current_file,
                            downloaded_mb=float(downloaded),
                            total_mb=float(total),
                            percent=float(percent),
                        )
                    )
                elif on_progress:
                    on_progress(DownloadProgress(status=line, current_file=current_file))
    finally:
        sel.close()

    returncode = process.wait()
    if returncode != 0:
        raise DownloadError(f"macrecovery.py failed (exit code {returncode})")

    return outdir
