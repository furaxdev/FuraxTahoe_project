"""Partitioning screen: visual partition bar, read-only.

This module NEVER writes to disk. It displays the real state
(via core.disk, itself read-only) and lets the user pick a target
partition. Actual shrinking / partition creation lives in
core/partitioner.py and is only triggered after explicit
confirmation, from a separate screen.
"""
from __future__ import annotations

import sys
from pathlib import Path

import customtkinter as ctk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.disk import Disk, Partition, list_disks, find_macos_candidate, UnsupportedPlatformError
from ui import theme

# Colors per partition type in the visual bar.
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
    """Proportional horizontal bar representing a disk."""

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
    """Full screen: disk list + macOS target selection."""

    def __init__(self, parent, on_continue, on_back=None, **kwargs):
        super().__init__(parent, fg_color=theme.BG, **kwargs)
        self.on_continue = on_continue
        self.on_back = on_back
        self.selected_partition: Partition | None = None
        self.disks: list[Disk] = []

        self._build()
        self.refresh()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=theme.PAD, pady=(theme.PAD, 8))

        ctk.CTkLabel(
            header,
            text="Choose where to install macOS Tahoe",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Select an existing partition, or shrink one to create a new one.",
            font=ctk.CTkFont(size=13),
            text_color=theme.TEXT_SECONDARY,
        ).pack(anchor="w", pady=(4, 0))

        self.disks_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.disks_container.pack(fill="both", expand=True, padx=theme.PAD, pady=8)

        self.info_card = theme.make_card(self)
        self.info_card.pack(fill="x", padx=theme.PAD, pady=(0, 8))
        self.info_label = ctk.CTkLabel(
            self.info_card,
            text="No partition selected.",
            justify="left",
            anchor="w",
            text_color=theme.TEXT_PRIMARY,
            font=ctk.CTkFont(size=13),
        )
        self.info_label.pack(fill="x", padx=16, pady=14)

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=theme.PAD, pady=(0, theme.PAD))

        left_buttons = ctk.CTkFrame(footer, fg_color="transparent")
        left_buttons.pack(side="left")

        if self.on_back:
            theme.make_secondary_button(
                left_buttons, "Back", command=self.on_back
            ).pack(side="left", padx=(0, 8))

        self.shrink_btn = theme.make_secondary_button(
            left_buttons, "Shrink an existing partition…", command=self._shrink_placeholder
        )
        self.shrink_btn.pack(side="left")

        self.continue_btn = theme.make_primary_button(
            footer, "Continue", command=self._continue, state="disabled"
        )
        self.continue_btn.pack(side="right")

    def refresh(self) -> None:
        for child in self.disks_container.winfo_children():
            child.destroy()

        try:
            self.disks = list_disks()
        except UnsupportedPlatformError as exc:
            ctk.CTkLabel(
                self.disks_container,
                text=str(exc),
                text_color=theme.DANGER,
                font=ctk.CTkFont(size=13),
                wraplength=600,
                justify="left",
            ).pack(anchor="w", pady=8)
            return
        except Exception as exc:  # noqa: BLE001 - surface any disk read failure
            ctk.CTkLabel(
                self.disks_container,
                text=f"Failed to read disk information: {exc}",
                text_color=theme.DANGER,
                font=ctk.CTkFont(size=13),
                wraplength=600,
                justify="left",
            ).pack(anchor="w", pady=8)
            return

        candidate = find_macos_candidate(self.disks)

        for disk in self.disks:
            card = theme.make_card(self.disks_container)
            card.pack(fill="x", pady=(0, 12))

            ctk.CTkLabel(
                card,
                text=f"{disk.path} ({disk.size_human})",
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
        star = ", already macOS-ready (empty HFS+/APFS)" if part.is_empty_macos_candidate else ""
        self.info_label.configure(
            text=(
                f"Selected partition: {part.path}\n"
                f"Size: {part.size_human}   •   Filesystem: {part.fstype or 'none'}{star}"
            )
        )
        self.continue_btn.configure(state="normal")
        self.refresh()

    def _shrink_placeholder(self) -> None:
        self.info_label.configure(
            text=(
                "Partition resizing isn't wired up yet in this version.\n"
                "For now, select an already free/empty partition above."
            )
        )

    def _continue(self) -> None:
        if self.selected_partition:
            self.on_continue(self.selected_partition)
