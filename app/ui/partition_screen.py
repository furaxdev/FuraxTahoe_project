"""Écran de partitionnement : barre visuelle des partitions, lecture seule.

Ce module n'écrit JAMAIS sur le disque. Il affiche l'état réel
(via core.disk, lui-même lecture seule) et laisse l'utilisateur
choisir une partition cible. Le rétrécissement / la création réelle
de partition vivent dans core/partitioner.py et sont déclenchés
seulement après confirmation explicite, depuis un écran séparé.
"""
from __future__ import annotations

import sys
from pathlib import Path

import customtkinter as ctk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.disk import Disk, Partition, list_disks, find_macos_candidate
from ui import theme

# Couleurs par type de partition dans la barre visuelle.
FSTYPE_COLORS = {
    "vfat": "#9AD1F5",
    "ntfs": "#F5C97A",
    "ext4": "#8FD18F",
    "swap": "#D9D9DC",
    "hfsplus": "#C9B3F0",
    "apfs": "#C9B3F0",
    None: "#E3E3E6",
}

MIN_SEGMENT_PX = 28


class PartitionBar(ctk.CTkFrame):
    """Barre horizontale proportionnelle représentant un disque."""

    def __init__(self, parent, disk: Disk, on_select, selected_path: str | None, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.disk = disk
        self.on_select = on_select
        self.selected_path = selected_path
        self._build()

    def _build(self) -> None:
        bar = ctk.CTkFrame(self, fg_color=theme.BORDER, corner_radius=theme.CORNER_RADIUS, height=56)
        bar.pack(fill="x", padx=0, pady=(0, 8))
        bar.pack_propagate(False)

        total = max(self.disk.size_bytes, 1)
        for part in self.disk.partitions:
            weight = max(part.size_bytes / total, 0.01)
            color = FSTYPE_COLORS.get(part.fstype, FSTYPE_COLORS[None])
            is_selected = part.path == self.selected_path

            seg = ctk.CTkButton(
                bar,
                text="",
                fg_color=color,
                hover_color="#B9D9FF" if not is_selected else color,
                corner_radius=0,
                border_width=2 if is_selected else 0,
                border_color=theme.ACCENT,
                command=lambda p=part: self.on_select(p),
            )
            seg.pack(side="left", fill="both", expand=True, padx=1)

        legend = ctk.CTkFrame(self, fg_color="transparent")
        legend.pack(fill="x")
        for part in self.disk.partitions:
            label = f"{part.path}  ({part.size_human}"
            label += f", {part.fstype})" if part.fstype else ")"
            if part.is_empty_macos_candidate:
                label += "  ★"
            ctk.CTkLabel(
                legend,
                text=label,
                text_color=theme.TEXT_SECONDARY if not part.is_empty_macos_candidate else theme.ACCENT,
                font=ctk.CTkFont(size=11, weight="bold" if part.is_empty_macos_candidate else "normal"),
            ).pack(side="left", padx=(0, 12))


class PartitionScreen(ctk.CTkFrame):
    """Écran complet : liste des disques + sélection de la cible macOS."""

    def __init__(self, parent, on_continue, **kwargs):
        super().__init__(parent, fg_color=theme.BG, **kwargs)
        self.on_continue = on_continue
        self.selected_partition: Partition | None = None
        self.disks: list[Disk] = []

        self._build()
        self.refresh()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=theme.PAD, pady=(theme.PAD, 8))

        ctk.CTkLabel(
            header,
            text="Choisis où installer macOS Tahoe",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Sélectionne une partition existante, ou réduis-en une pour en créer une nouvelle.",
            font=ctk.CTkFont(size=13),
            text_color=theme.TEXT_SECONDARY,
        ).pack(anchor="w", pady=(4, 0))

        self.disks_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.disks_container.pack(fill="both", expand=True, padx=theme.PAD, pady=8)

        self.info_card = theme.make_card(self)
        self.info_card.pack(fill="x", padx=theme.PAD, pady=(0, 8))
        self.info_label = ctk.CTkLabel(
            self.info_card,
            text="Aucune partition sélectionnée.",
            justify="left",
            anchor="w",
            text_color=theme.TEXT_PRIMARY,
            font=ctk.CTkFont(size=13),
        )
        self.info_label.pack(fill="x", padx=16, pady=14)

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        self.shrink_btn = theme.make_secondary_button(
            footer, "Réduire une partition existante…", command=self._shrink_placeholder
        )
        self.shrink_btn.pack(side="left")

        self.continue_btn = theme.make_primary_button(
            footer, "Continuer", command=self._continue, state="disabled"
        )
        self.continue_btn.pack(side="right")

    def refresh(self) -> None:
        for child in self.disks_container.winfo_children():
            child.destroy()

        self.disks = list_disks()
        candidate = find_macos_candidate(self.disks)

        for disk in self.disks:
            card = theme.make_card(self.disks_container)
            card.pack(fill="x", pady=(0, 12))

            ctk.CTkLabel(
                card,
                text=f"{disk.path}  —  {disk.size_human}",
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color=theme.TEXT_PRIMARY,
            ).pack(anchor="w", padx=16, pady=(14, 4))

            bar = PartitionBar(
                card,
                disk,
                on_select=self._select_partition,
                selected_path=self.selected_partition.path if self.selected_partition else None,
            )
            bar.pack(fill="x", padx=16, pady=(0, 14))

        if candidate and not self.selected_partition:
            self._select_partition(candidate)

    def _select_partition(self, part: Partition) -> None:
        self.selected_partition = part
        star = " — déjà prête pour macOS (HFS+/APFS vide)" if part.is_empty_macos_candidate else ""
        self.info_label.configure(
            text=(
                f"Partition sélectionnée : {part.path}\n"
                f"Taille : {part.size_human}   •   Système de fichiers : {part.fstype or 'aucun'}{star}"
            )
        )
        self.continue_btn.configure(state="normal")
        self.refresh()

    def _shrink_placeholder(self) -> None:
        self.info_label.configure(
            text=(
                "Le redimensionnement de partition n'est pas encore branché dans cette version.\n"
                "Pour l'instant, sélectionne une partition déjà libre/vide ci-dessus."
            )
        )

    def _continue(self) -> None:
        if self.selected_partition:
            self.on_continue(self.selected_partition)
