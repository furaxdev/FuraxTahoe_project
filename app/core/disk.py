"""Lecture seule de l'état des disques/partitions via lsblk.

Aucune fonction de ce module n'écrit sur le disque. L'écriture
(redimensionnement, création de partition, installeur) vit dans
des modules séparés et explicitement nommés (partitioner.py, etc.)
pour que le risque soit toujours visible dans le nom du fichier
qu'on modifie.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field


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
    """lsblk -b donne déjà des octets ; fallback si jamais -b est absent."""
    try:
        return int(size_str)
    except (TypeError, ValueError):
        return 0


def list_disks() -> list[Disk]:
    """Énumère les disques et partitions réels, en lecture seule.

    N'utilise jamais sudo : lsblk lit /sys et /proc, accessible à
    un utilisateur normal. Si lsblk échoue, lève une exception —
    pas de valeur par défaut silencieuse sur de l'info disque.
    """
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
    for unit in ("o", "Ko", "Mo", "Go", "To"):
        if size < 1024 or unit == "To":
            return f"{size:.1f} {unit}" if unit != "o" else f"{int(size)} {unit}"
        size /= 1024
    return f"{size:.1f} To"


def find_macos_candidate(disks: list[Disk]) -> Partition | None:
    """Retourne la première partition HFS+/APFS vide trouvée, sinon None."""
    for disk in disks:
        for part in disk.macos_candidates:
            return part
    return None
