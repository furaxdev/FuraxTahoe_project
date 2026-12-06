"""Read-only disk/partition state via lsblk.

No function in this module writes to disk. Writing (resizing,
partition creation, installer) lives in separate, explicitly named
modules (partitioner.py, etc.) so the risk always stays visible in
the name of the file being touched.
"""
from __future__ import annotations

import json
import platform
import subprocess
from dataclasses import dataclass, field


class UnsupportedPlatformError(RuntimeError):
    pass


@dataclass
class Partition:
    name: str
    path: str
    size_bytes: int
    size_human: str
    fstype: str | None
    mountpoint: str | None
    start_sector: int | None = None
    end_sector: int | None = None

    @property
    def is_empty_macos_candidate(self) -> bool:
        return self.fstype in ("hfsplus", "apfs") and not self.mountpoint


@dataclass
class Disk:
    name: str
    path: str
    size_bytes: int
    size_human: str
    partitions: list[Partition] = field(default_factory=list)

    @property
    def macos_candidates(self) -> list[Partition]:
        return [p for p in self.partitions if p.is_empty_macos_candidate]


def _size_to_bytes(size_str: str) -> int:
    """lsblk -b already returns bytes; fallback if -b is ever missing."""
    try:
        return int(size_str)
    except (TypeError, ValueError):
        return 0


def list_disks() -> list[Disk]:
    """Enumerates real disks and partitions, read-only.

    Never uses sudo: lsblk reads /sys and /proc, accessible to a
    regular user. If lsblk fails, raises an exception. No silent
    default on disk info.
    """
    if platform.system() != "Linux":
        raise UnsupportedPlatformError(
            f"Disk detection currently only supports Linux (lsblk), "
            f"not {platform.system()}. Windows support is tracked in the roadmap."
        )

    out = subprocess.run(
        ["lsblk", "-J", "-b", "-o", "NAME,SIZE,FSTYPE,MOUNTPOINT,TYPE,PATH"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(out.stdout)

    disks: list[Disk] = []
    for dev in data.get("blockdevices", []):
        if dev.get("type") != "disk":
            continue
        if dev.get("name", "").startswith("zram"):
            continue

        disk = Disk(
            name=dev["name"],
            path=dev.get("path", f"/dev/{dev['name']}"),
            size_bytes=_size_to_bytes(dev.get("size")),
            size_human=_human_size(_size_to_bytes(dev.get("size"))),
        )

        for child in dev.get("children", []) or []:
            if child.get("type") != "part":
                continue
            size_b = _size_to_bytes(child.get("size"))
            disk.partitions.append(
                Partition(
                    name=child["name"],
                    path=child.get("path", f"/dev/{child['name']}"),
                    size_bytes=size_b,
                    size_human=_human_size(size_b),
                    fstype=child.get("fstype"),
                    mountpoint=child.get("mountpoint"),
                )
            )

        disks.append(disk)

    return disks


def _human_size(size_bytes: int) -> str:
    size = float(size_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def find_macos_candidate(disks: list[Disk]) -> Partition | None:
    """Returns the first empty HFS+/APFS partition found, else None."""
    for disk in disks:
        for part in disk.macos_candidates:
            return part
    return None
