"""Download screen: shows real-time progress of the BaseSystem download.

Runs download_basesystem() in a background thread (network I/O must
never block the Tkinter main loop) and polls a thread-safe queue to
update the progress bar on the UI thread.
"""
from __future__ import annotations

import queue
import sys
import threading
from pathlib import Path

import customtkinter as ctk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.downloader import DownloadError, DownloadProgress, download_basesystem
from ui import theme

POLL_INTERVAL_MS = 100


class DownloadScreen(ctk.CTkFrame):
    def __init__(self, parent, outdir: Path, on_done, on_error=None, on_back=None, **kwargs):
        super().__init__(parent, fg_color=theme.BG, **kwargs)
        self.outdir = outdir
        self.on_done = on_done
        self.on_error = on_error
        self.on_back = on_back
        self._queue: queue.Queue[DownloadProgress | Exception | None] = queue.Queue()
        self._polling = False

        self._build()
        self._start_download()

    def _build(self) -> None:
        center = ctk.CTkFrame(self, fg_color="transparent")
        center.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            center,
            text="Downloading macOS Tahoe",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(pady=(0, 4))

        self.file_label = ctk.CTkLabel(
            center,
            text="Connecting to Apple's servers…",
            font=ctk.CTkFont(size=13),
            text_color=theme.TEXT_SECONDARY,
        )
        self.file_label.pack(pady=(0, 20))

        self.progress_bar = ctk.CTkProgressBar(
            center,
            width=420,
            height=10,
            corner_radius=5,
            progress_color=theme.ACCENT,
            fg_color=theme.BORDER,
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=(0, 10))

        self.percent_label = ctk.CTkLabel(
            center,
            text="0%",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        )
        self.percent_label.pack()

        self.actions_frame = ctk.CTkFrame(center, fg_color="transparent")
        self.actions_frame.pack(pady=(20, 0))
        # Buttons are created lazily in _finish_error(), hidden until needed.

    def _start_download(self) -> None:
        # Reset UI state in case this is a retry.
        for child in self.actions_frame.winfo_children():
            child.destroy()
        self.progress_bar.set(0)
        self.percent_label.configure(text="0%")
        self.file_label.configure(
            text="Connecting to Apple's servers…", text_color=theme.TEXT_SECONDARY
        )

        def run() -> None:
            try:
                download_basesystem(self.outdir, on_progress=self._queue.put)
                self._queue.put(None)  # sentinel: success
            except DownloadError as exc:
                self._queue.put(exc)
            except Exception as exc:  # noqa: BLE001 - surface any failure to the UI
                self._queue.put(DownloadError(f"Unexpected error: {exc}"))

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
                self._apply_progress(item)
        except queue.Empty:
            pass

        self.after(POLL_INTERVAL_MS, self._poll_queue)

    def _apply_progress(self, progress: DownloadProgress) -> None:
        if progress.current_file:
            self.file_label.configure(text=f"Downloading {progress.current_file}…")

        if progress.percent is not None:
            self.progress_bar.set(progress.percent / 100)
            self.percent_label.configure(
                text=f"{progress.percent:.0f}%  ({progress.downloaded_mb:.0f} / {progress.total_mb:.0f} MB)"
            )

    def _finish_success(self) -> None:
        self.progress_bar.set(1)
        self.percent_label.configure(text="100%")
        self.file_label.configure(text="Download complete.")
        self.on_done(self.outdir)

    def _finish_error(self, exc: Exception) -> None:
        self.file_label.configure(text=f"Download failed: {exc}", text_color=theme.DANGER)

        theme.make_primary_button(
            self.actions_frame, "Retry", command=self._start_download
        ).pack(side="left", padx=(0, 8))

        if self.on_back:
            theme.make_secondary_button(
                self.actions_frame, "Back", command=self.on_back
            ).pack(side="left")

        if self.on_error:
            self.on_error(exc)
