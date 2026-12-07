"""EFI build screen: shows progress while downloading OpenCore/kexts
and assembling the patched EFI tree.

Unlike the BaseSystem download, efi_builder.build_efi() reports
coarse step-by-step text (not a byte-level percentage), so this
screen uses an indeterminate progress bar rather than a precise one.
"""
from __future__ import annotations

import queue
import sys
import threading
from pathlib import Path

import customtkinter as ctk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.efi_builder import EFIBuildError, build_efi
from ui import theme

POLL_INTERVAL_MS = 100


class EFIBuildScreen(ctk.CTkFrame):
    def __init__(self, parent, outdir: Path, cache_dir: Path, on_done, on_error=None, on_back=None, **kwargs):
        super().__init__(parent, fg_color=theme.BG, **kwargs)
        self.outdir = outdir
        self.cache_dir = cache_dir
        self.on_done = on_done
        self.on_error = on_error
        self.on_back = on_back
        self._queue: queue.Queue[str | Exception | None] = queue.Queue()
        self._polling = False

        self._build()
        self._start_build()

    def _build(self) -> None:
        center = ctk.CTkFrame(self, fg_color="transparent")
        center.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            center,
            text="Building your EFI",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(pady=(0, 4))

        self.status_label = ctk.CTkLabel(
            center,
            text="Starting…",
            font=ctk.CTkFont(size=13),
            text_color=theme.TEXT_SECONDARY,
            wraplength=420,
        )
        self.status_label.pack(pady=(0, 20))

        self.progress_bar = ctk.CTkProgressBar(
            center,
            width=420,
            height=10,
            corner_radius=5,
            progress_color=theme.ACCENT,
            fg_color=theme.BORDER,
            mode="indeterminate",
        )
        self.progress_bar.pack(pady=(0, 10))
        self.progress_bar.start()

        self.actions_frame = ctk.CTkFrame(center, fg_color="transparent")
        self.actions_frame.pack(pady=(20, 0))
        # Buttons are created lazily in _finish_error(), hidden until needed.

    def _start_build(self) -> None:
        for child in self.actions_frame.winfo_children():
            child.destroy()
        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start()
        self.status_label.configure(text="Starting…", text_color=theme.TEXT_SECONDARY)

        def run() -> None:
            try:
                build_efi(self.outdir, self.cache_dir, on_progress=self._queue.put)
                self._queue.put(None)  # sentinel: success
            except EFIBuildError as exc:
                self._queue.put(exc)
            except Exception as exc:  # noqa: BLE001 - surface any failure to the UI
                self._queue.put(EFIBuildError(f"Unexpected error: {exc}"))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()

        if not self._polling:
            self._polling = True
            self.after(POLL_INTERVAL_MS, self._poll_queue)

    def _poll_queue(self) -> None:
        try:
            while True:
                item = self._queue.get_nowait()
                if item is None:
                    self._polling = False
                    self._finish_success()
                    return
                if isinstance(item, Exception):
                    self._polling = False
                    self._finish_error(item)
                    return
                self.status_label.configure(text=item, text_color=theme.TEXT_SECONDARY)
        except queue.Empty:
            pass

        self.after(POLL_INTERVAL_MS, self._poll_queue)

    def _finish_success(self) -> None:
        self.progress_bar.stop()
        self.progress_bar.configure(mode="determinate")
        self.progress_bar.set(1)
        self.status_label.configure(text="EFI build complete.", text_color=theme.TEXT_PRIMARY)
        self.on_done(self.outdir)

    def _finish_error(self, exc: Exception) -> None:
        self.progress_bar.stop()
        self.status_label.configure(text=f"Build failed: {exc}", text_color=theme.DANGER)

        theme.make_primary_button(
            self.actions_frame, "Retry", command=self._start_build
        ).pack(side="left", padx=(0, 8))

        if self.on_back:
            theme.make_secondary_button(
                self.actions_frame, "Back", command=self.on_back
            ).pack(side="left")

        if self.on_error:
            self.on_error(exc)
