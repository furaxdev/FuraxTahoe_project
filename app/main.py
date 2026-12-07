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

from core.instructions import InstallContext
from ui import theme
from ui.partition_screen import PartitionScreen
from ui.download_screen import DownloadScreen
from ui.efi_build_screen import EFIBuildScreen
from ui.instructions_screen import InstructionsScreen

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
DOWNLOADS_DIR = Path(__file__).resolve().parents[1] / "downloads"
EFI_OUTPUT_DIR = Path(__file__).resolve().parents[1] / "build" / "EFI"
EFI_CACHE_DIR = Path(__file__).resolve().parents[1] / "build" / "cache"
INSTRUCTIONS_DIR = Path(__file__).resolve().parents[1] / "build" / "instructions"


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
            text="macOS Tahoe on ThinkPad L540, dual-boot, no USB drive.",
            font=ctk.CTkFont(size=13),
            text_color=theme.TEXT_SECONDARY,
        ).pack(pady=(4, 28))

        theme.make_primary_button(
            center, "Get started", command=self.show_partitioning, width=220
        ).pack()

    def show_partitioning(self) -> None:
        self._clear()
        screen = PartitionScreen(
            self, on_continue=self._on_partition_chosen, on_back=self.show_welcome
        )
        screen.pack(fill="both", expand=True)
        self._current_screen = screen

    def _on_partition_chosen(self, partition) -> None:
        # Stored for the not-yet-implemented "write EFI to this
        # partition" step. Not used by download or EFI build, which
        # only need a scratch directory, not the final target disk.
        self.chosen_partition = partition
        self.show_download()

    def show_download(self) -> None:
        self._clear()
        screen = DownloadScreen(
            self,
            outdir=DOWNLOADS_DIR,
            on_done=self._on_download_done,
            on_error=self._on_download_error,
            on_back=self.show_partitioning,
        )
        screen.pack(fill="both", expand=True)
        self._current_screen = screen

    def _on_download_done(self, outdir: Path) -> None:
        self.basesystem_dir = outdir
        self.show_efi_build()

    def _on_download_error(self, exc: Exception) -> None:
        print(f"[FuraxTahoe] Download error: {exc}")

    def show_efi_build(self) -> None:
        self._clear()
        screen = EFIBuildScreen(
            self,
            outdir=EFI_OUTPUT_DIR,
            cache_dir=EFI_CACHE_DIR,
            on_done=self._on_efi_build_done,
            on_error=self._on_efi_build_error,
            on_back=self.show_download,
        )
        screen.pack(fill="both", expand=True)
        self._current_screen = screen

    def _on_efi_build_done(self, outdir: Path) -> None:
        self.efi_dir = outdir
        self.show_instructions()

    def _on_efi_build_error(self, exc: Exception) -> None:
        print(f"[FuraxTahoe] EFI build error: {exc}")

    def show_instructions(self) -> None:
        self._clear()
        ctx = InstallContext(
            partition_path=self.chosen_partition.path,
            partition_size_human=self.chosen_partition.size_human,
            efi_dir=str(self.efi_dir),
        )
        screen = InstructionsScreen(self, ctx=ctx, outdir=INSTRUCTIONS_DIR)
        screen.pack(fill="both", expand=True)
        self._current_screen = screen


def main() -> None:
    app = FuraxTahoeApp()
    app.mainloop()


if __name__ == "__main__":
    main()
