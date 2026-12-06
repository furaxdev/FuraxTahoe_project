"""FuraxTahoe app entry point.

Launches the CustomTkinter window: welcome screen -> partitioning.
Next steps (BaseSystem download, installer writing, EFI generation,
Vercel publishing) will be wired up one by one, each behind an
explicit confirmation given the level of risk involved.
"""
from __future__ import annotations

import sys
from pathlib import Path

import customtkinter as ctk
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ui import theme
from ui.partition_screen import PartitionScreen

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


class FuraxTahoeApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        theme.apply_theme()

        self.title("FuraxTahoe")
        self.geometry("820x640")
        self.configure(fg_color=theme.BG)
        self.minsize(720, 560)

        self._current_screen: ctk.CTkFrame | None = None
        self.show_welcome()

    def _clear(self) -> None:
        if self._current_screen is not None:
            self._current_screen.destroy()

    def show_welcome(self) -> None:
        self._clear()
        screen = ctk.CTkFrame(self, fg_color=theme.BG)
        screen.pack(fill="both", expand=True)
        self._current_screen = screen

        center = ctk.CTkFrame(screen, fg_color="transparent")
        center.place(relx=0.5, rely=0.5, anchor="center")

        logo_path = ASSETS_DIR / "logo_256.png"
        if logo_path.exists():
            pil_img = Image.open(logo_path)
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(140, 140))
            ctk.CTkLabel(center, image=ctk_img, text="").pack(pady=(0, 24))

        ctk.CTkLabel(
            center,
            text="FuraxTahoe",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack()

        ctk.CTkLabel(
            center,
            text="macOS Tahoe on ThinkPad L540 — dual-boot, no USB drive.",
            font=ctk.CTkFont(size=13),
            text_color=theme.TEXT_SECONDARY,
        ).pack(pady=(4, 28))

        theme.make_primary_button(
            center, "Get started", command=self.show_partitioning, width=220
        ).pack()

    def show_partitioning(self) -> None:
        self._clear()
        screen = PartitionScreen(self, on_continue=self._on_partition_chosen)
        screen.pack(fill="both", expand=True)
        self._current_screen = screen

    def _on_partition_chosen(self, partition) -> None:
        # Next step (download + EFI + writing) not wired up yet —
        # just displaying the selection to validate the flow.
        print(f"[FuraxTahoe] Partition chosen: {partition.path} ({partition.size_human})")


def main() -> None:
    app = FuraxTahoeApp()
    app.mainloop()


if __name__ == "__main__":
    main()
