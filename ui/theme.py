"""Unified theme system for the AI Agent client."""
import customtkinter as ctk


class Theme:
    # === Color tokens ===
    BG_MAIN = ("#FFFFFF", "#1A1A1A")
    BG_SIDEBAR = ("#F7F7F8", "#161618")
    BG_INPUT = ("#F4F4F5", "#2A2A2D")
    BG_INPUT_FOCUS = ("#FFFFFF", "#333336")

    BG_USER_BUBBLE = ("#EFF6FF", "#1E3A5F")
    BG_ASSISTANT_BUBBLE = ("#F7F7F8", "#222225")
    BG_REASONING = ("#F0F0F2", "#2A2A2D")
    BG_TOOL_CARD = ("#FFF7ED", "#3D2E1B")
    BG_CODE = ("#1E1E1E", "#0F0F0F")

    TEXT_PRIMARY = ("#1F1F1F", "#F5F5F5")
    TEXT_SECONDARY = ("#6B6B6B", "#A0A0A0")
    TEXT_MUTED = ("#9CA3AF", "#6B6B6B")
    TEXT_CODE = ("#E4E4E7", "#E4E4E7")
    TEXT_REASONING = ("#6B7280", "#9CA3AF")

    ACCENT_USER = ("#2563EB", "#60A5FA")
    ACCENT_ASSISTANT = ("#374151", "#D1D5DB")
    ACCENT_TOOL = ("#C2410C", "#FB923C")
    ACCENT_SYSTEM = ("#15803D", "#4ADE80")

    BORDER = ("#E5E7EB", "#3A3A3D")
    BORDER_ACTIVE = ("#2563EB", "#60A5FA")
    SEPARATOR = ("#EAEAEA", "#2A2A2D")

    HOVER = ("#F4F4F5", "#2A2A2D")
    SELECTED = ("#E0E7FF", "#1E3A5F")

    # === Fonts ===
    FONT_FAMILY = "Segoe UI"
    FONT_CODE = "Consolas"

    SIZE_HEADER = 16
    SIZE_SUBHEADER = 13
    SIZE_BODY = 13
    SIZE_SMALL = 11
    SIZE_TINY = 10
    SIZE_CODE = 12

    # === Spacing ===
    SPACE_XS = 4
    SPACE_SM = 8
    SPACE_MD = 12
    SPACE_LG = 16
    SPACE_XL = 24

    # === Radius ===
    RADIUS_SM = 6
    RADIUS_MD = 10
    RADIUS_LG = 14

    @classmethod
    def font(cls, size: int = None, weight: str = "normal", slant: str = "roman", family: str = None):
        return ctk.CTkFont(
            family=family or cls.FONT_FAMILY,
            size=size or cls.SIZE_BODY,
            weight=weight,
            slant=slant,
        )

    @classmethod
    def code_font(cls, size: int = None):
        return ctk.CTkFont(family=cls.FONT_CODE, size=size or cls.SIZE_CODE)

    @classmethod
    def apply_appearance(cls, mode: str = "Light"):
        ctk.set_appearance_mode(mode)
        ctk.set_default_color_theme("blue")
