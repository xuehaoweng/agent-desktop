"""Small reusable dialogs (rename, confirm)."""
import customtkinter as ctk
from typing import Callable, Optional
from .theme import Theme


class InputDialog(ctk.CTkToplevel):
    """Modal single-field input dialog."""

    def __init__(
        self,
        master,
        title: str,
        prompt: str,
        initial: str = "",
        confirm_label: str = "OK",
        on_confirm: Optional[Callable[[str], None]] = None,
    ):
        super().__init__(master)
        self.on_confirm = on_confirm

        self.title(title)
        self.geometry("420x180")
        self.resizable(False, False)
        self.configure(fg_color=Theme.BG_MAIN)
        self.transient(master)
        self.after(50, self.grab_set)
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        ctk.CTkLabel(
            self,
            text=prompt,
            font=Theme.font(Theme.SIZE_BODY, weight="bold"),
            text_color=Theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=Theme.SPACE_LG, pady=(Theme.SPACE_LG, Theme.SPACE_XS))

        self.entry = ctk.CTkEntry(
            self,
            height=36,
            corner_radius=Theme.RADIUS_MD,
            font=Theme.font(Theme.SIZE_BODY),
            fg_color=Theme.BG_INPUT,
            text_color=Theme.TEXT_PRIMARY,
            border_width=1,
            border_color=Theme.BORDER,
        )
        self.entry.pack(fill="x", padx=Theme.SPACE_LG, pady=(0, Theme.SPACE_MD))
        self.entry.insert(0, initial)
        self.entry.select_range(0, "end")
        self.entry.focus()
        self.entry.bind("<Return>", self._confirm)
        self.entry.bind("<Escape>", self._cancel)

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(
            fill="x",
            padx=Theme.SPACE_LG,
            pady=(0, Theme.SPACE_LG),
        )

        ctk.CTkButton(
            footer,
            text="Cancel",
            command=self._cancel,
            height=34,
            width=88,
            corner_radius=Theme.RADIUS_MD,
            font=Theme.font(Theme.SIZE_BODY),
            fg_color="transparent",
            hover_color=Theme.HOVER,
            text_color=Theme.TEXT_SECONDARY,
            border_width=1,
            border_color=Theme.BORDER,
        ).pack(side="right", padx=(Theme.SPACE_SM, 0))

        ctk.CTkButton(
            footer,
            text=confirm_label,
            command=self._confirm,
            height=34,
            width=88,
            corner_radius=Theme.RADIUS_MD,
            font=Theme.font(Theme.SIZE_BODY, weight="bold"),
            fg_color=Theme.ACCENT_USER,
            hover_color=("#1D4ED8", "#3B82F6"),
            text_color=("#FFFFFF", "#FFFFFF"),
        ).pack(side="right")

    def _confirm(self, _event=None):
        value = self.entry.get().strip()
        if not value:
            return
        if self.on_confirm:
            self.on_confirm(value)
        self.destroy()

    def _cancel(self, _event=None):
        self.destroy()


class ConfirmDialog(ctk.CTkToplevel):
    """Modal yes/no confirmation dialog."""

    def __init__(
        self,
        master,
        title: str,
        message: str,
        confirm_label: str = "Delete",
        destructive: bool = True,
        on_confirm: Optional[Callable[[], None]] = None,
    ):
        super().__init__(master)
        self.on_confirm = on_confirm

        self.title(title)
        self.geometry("420x180")
        self.resizable(False, False)
        self.configure(fg_color=Theme.BG_MAIN)
        self.transient(master)
        self.after(50, self.grab_set)
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        ctk.CTkLabel(
            self,
            text=title,
            font=Theme.font(Theme.SIZE_HEADER, weight="bold"),
            text_color=Theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", padx=Theme.SPACE_LG, pady=(Theme.SPACE_LG, Theme.SPACE_XS))

        ctk.CTkLabel(
            self,
            text=message,
            font=Theme.font(Theme.SIZE_BODY),
            text_color=Theme.TEXT_SECONDARY,
            anchor="w",
            wraplength=380,
            justify="left",
        ).pack(fill="x", padx=Theme.SPACE_LG, pady=(0, Theme.SPACE_MD))

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(
            fill="x",
            padx=Theme.SPACE_LG,
            pady=(0, Theme.SPACE_LG),
        )

        ctk.CTkButton(
            footer,
            text="Cancel",
            command=self._cancel,
            height=34,
            width=88,
            corner_radius=Theme.RADIUS_MD,
            font=Theme.font(Theme.SIZE_BODY),
            fg_color="transparent",
            hover_color=Theme.HOVER,
            text_color=Theme.TEXT_SECONDARY,
            border_width=1,
            border_color=Theme.BORDER,
        ).pack(side="right", padx=(Theme.SPACE_SM, 0))

        accent = ("#DC2626", "#EF4444") if destructive else Theme.ACCENT_USER
        hover = ("#B91C1C", "#DC2626") if destructive else ("#1D4ED8", "#3B82F6")

        ctk.CTkButton(
            footer,
            text=confirm_label,
            command=self._confirm,
            height=34,
            width=88,
            corner_radius=Theme.RADIUS_MD,
            font=Theme.font(Theme.SIZE_BODY, weight="bold"),
            fg_color=accent,
            hover_color=hover,
            text_color=("#FFFFFF", "#FFFFFF"),
        ).pack(side="right")

        self.bind("<Escape>", lambda e: self._cancel())
        self.bind("<Return>", lambda e: self._confirm())

    def _confirm(self):
        if self.on_confirm:
            self.on_confirm()
        self.destroy()

    def _cancel(self):
        self.destroy()
