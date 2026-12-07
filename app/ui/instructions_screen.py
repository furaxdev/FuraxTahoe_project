"""Final screen: generates the local instructions page.

Deliberately does NOT publish anywhere (e.g. Vercel) - publishing to
a third-party service is a separate, explicit action the project
hasn't implemented yet (and should require clear confirmation before
it ever does, since it's a visible, external action).
"""
from __future__ import annotations

import sys
from pathlib import Path

import customtkinter as ctk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.instructions import InstallContext, write_instructions
from ui import theme


class InstructionsScreen(ctk.CTkFrame):
    def __init__(self, parent, ctx: InstallContext, outdir: Path, **kwargs):
        super().__init__(parent, fg_color=theme.BG, **kwargs)
        self.ctx = ctx
        self.outdir = outdir
        self._build()

    def _build(self) -> None:
        center = ctk.CTkFrame(self, fg_color="transparent")
        center.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            center,
            text="All set",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(pady=(0, 8))

        try:
            html_path = write_instructions(self.ctx, self.outdir)
            status_text = f"Instructions page generated:\n{html_path}"
            status_color = theme.TEXT_SECONDARY
        except Exception as exc:  # noqa: BLE001 - surface any write failure
            status_text = f"Failed to generate instructions: {exc}"
            status_color = theme.DANGER

        ctk.CTkLabel(
            center,
            text=status_text,
            font=ctk.CTkFont(size=13),
            text_color=status_color,
            wraplength=500,
            justify="center",
        ).pack(pady=(0, 20))

        ctk.CTkLabel(
            center,
            text="Publishing this page online (e.g. to Vercel) isn't wired up yet.\nFor now, open the HTML file above in a browser.",
            font=ctk.CTkFont(size=12),
            text_color=theme.TEXT_SECONDARY,
            wraplength=500,
            justify="center",
        ).pack()
