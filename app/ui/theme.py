"""Shared visual theme: clean, white, rounded — no neon."""
from __future__ import annotations

import customtkinter as ctk

BG = "#F5F5F7"            # very light grey background, macOS-style
CARD_BG = "#FFFFFF"
TEXT_PRIMARY = "#1D1D1F"
TEXT_SECONDARY = "#6E6E73"
ACCENT = "#2E6FD6"        # blue, matching the disc logo
ACCENT_HOVER = "#2659B0"
DANGER = "#D64545"
BORDER = "#E3E3E6"

CORNER_RADIUS = 16
PAD = 20


def apply_theme() -> None:
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")  # base, colors overridden per widget


def make_card(parent) -> ctk.CTkFrame:
    return ctk.CTkFrame(
        parent,
        fg_color=CARD_BG,
        corner_radius=CORNER_RADIUS,
        border_width=1,
        border_color=BORDER,
    )


def make_primary_button(parent, text: str, command=None, **kwargs) -> ctk.CTkButton:
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        fg_color=ACCENT,
        hover_color=ACCENT_HOVER,
        text_color="#FFFFFF",
        corner_radius=CORNER_RADIUS,
        height=44,
        font=ctk.CTkFont(size=14, weight="bold"),
        **kwargs,
    )


def make_secondary_button(parent, text: str, command=None, **kwargs) -> ctk.CTkButton:
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        fg_color="transparent",
        hover_color=BORDER,
        text_color=TEXT_PRIMARY,
        border_width=1,
        border_color=BORDER,
        corner_radius=CORNER_RADIUS,
        height=44,
        font=ctk.CTkFont(size=14),
        **kwargs,
    )
