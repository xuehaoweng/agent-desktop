import customtkinter as ctk
import tkinter as tk
from typing import Callable, List
from models.conversation import Conversation
from .theme import Theme
from .dialogs import InputDialog, ConfirmDialog


class Sidebar(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_new_chat: Callable,
        on_select_chat: Callable[[int], None],
        on_settings: Callable,
        on_rename_chat: Callable[[int, str], None] | None = None,
        on_delete_chat: Callable[[int], None] | None = None,
        **kwargs,
    ):
        super().__init__(
            master,
            width=240,
            fg_color=Theme.BG_SIDEBAR,
            corner_radius=0,
            **kwargs,
        )
        self.on_new_chat = on_new_chat
        self.on_select_chat = on_select_chat
        self.on_settings = on_settings
        self.on_rename_chat = on_rename_chat
        self.on_delete_chat = on_delete_chat
        self.chat_rows: dict[int, ChatRow] = {}
        self._active_chat_id: int | None = None

        self._setup_ui()

    # Compatibility: old code referenced sidebar.chat_buttons[cid]
    @property
    def chat_buttons(self):
        return {cid: row.button for cid, row in self.chat_rows.items()}

    def _setup_ui(self):
        brand_frame = ctk.CTkFrame(self, fg_color="transparent")
        brand_frame.pack(fill="x", padx=Theme.SPACE_LG, pady=(Theme.SPACE_LG, Theme.SPACE_MD))

        ctk.CTkLabel(
            brand_frame,
            text="✦ AI Agent",
            font=Theme.font(Theme.SIZE_HEADER, weight="bold"),
            text_color=Theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(side="left")

        self.new_btn = ctk.CTkButton(
            self,
            text="+  New Chat",
            command=self.on_new_chat,
            height=36,
            corner_radius=Theme.RADIUS_MD,
            font=Theme.font(Theme.SIZE_BODY, weight="bold"),
            fg_color=Theme.ACCENT_USER,
            hover_color=("#1D4ED8", "#3B82F6"),
            text_color=("#FFFFFF", "#FFFFFF"),
            anchor="w",
        )
        self.new_btn.pack(fill="x", padx=Theme.SPACE_MD, pady=(0, Theme.SPACE_MD))

        ctk.CTkLabel(
            self,
            text="RECENT",
            font=Theme.font(Theme.SIZE_TINY, weight="bold"),
            text_color=Theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", padx=Theme.SPACE_LG, pady=(Theme.SPACE_SM, Theme.SPACE_XS))

        self.scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=Theme.BORDER,
            scrollbar_button_hover_color=Theme.TEXT_MUTED,
        )
        self.scroll_frame.pack(
            fill="both",
            expand=True,
            padx=Theme.SPACE_SM,
            pady=(0, Theme.SPACE_SM),
        )

        ctk.CTkFrame(self, height=1, fg_color=Theme.SEPARATOR).pack(
            fill="x", padx=Theme.SPACE_MD
        )

        self.settings_btn = ctk.CTkButton(
            self,
            text="⚙  Settings",
            command=self.on_settings,
            height=34,
            corner_radius=Theme.RADIUS_MD,
            font=Theme.font(Theme.SIZE_BODY),
            fg_color="transparent",
            hover_color=Theme.HOVER,
            text_color=Theme.TEXT_SECONDARY,
            anchor="w",
        )
        self.settings_btn.pack(
            fill="x",
            padx=Theme.SPACE_MD,
            pady=(Theme.SPACE_SM, Theme.SPACE_MD),
        )

    def load_conversations(self, conversations: List[Conversation]):
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        self.chat_rows.clear()

        for conv in conversations:
            row = ChatRow(
                self.scroll_frame,
                conversation=conv,
                on_select=self._select_chat,
                on_rename=self._handle_rename,
                on_delete=self._handle_delete,
            )
            row.pack(fill="x", pady=1, padx=Theme.SPACE_XS)
            self.chat_rows[conv.id] = row

        if self._active_chat_id is not None and self._active_chat_id in self.chat_rows:
            self._highlight(self._active_chat_id)

    def _highlight(self, chat_id: int):
        for bid, row in self.chat_rows.items():
            row.set_selected(bid == chat_id)

    def set_active(self, chat_id: int):
        self._active_chat_id = chat_id
        if chat_id in self.chat_rows:
            self._highlight(chat_id)

    def _select_chat(self, chat_id: int):
        self.set_active(chat_id)
        self.on_select_chat(chat_id)

    def _handle_rename(self, chat_id: int, current_title: str):
        def confirm(new_title: str):
            if new_title and new_title != current_title and self.on_rename_chat:
                self.on_rename_chat(chat_id, new_title)
        InputDialog(
            self.winfo_toplevel(),
            title="Rename Conversation",
            prompt="New title",
            initial=current_title,
            confirm_label="Rename",
            on_confirm=confirm,
        )

    def _handle_delete(self, chat_id: int, title: str):
        def confirm():
            if self.on_delete_chat:
                self.on_delete_chat(chat_id)
        ConfirmDialog(
            self.winfo_toplevel(),
            title="Delete Conversation",
            message=f'"{title}" and all of its messages will be permanently removed.',
            confirm_label="Delete",
            destructive=True,
            on_confirm=confirm,
        )


class ChatRow(ctk.CTkFrame):
    """A single conversation row: title button + hover-reveal ⋯ menu."""

    def __init__(
        self,
        master,
        conversation: Conversation,
        on_select: Callable[[int], None],
        on_rename: Callable[[int, str], None],
        on_delete: Callable[[int, str], None],
        **kwargs,
    ):
        super().__init__(
            master,
            fg_color="transparent",
            corner_radius=Theme.RADIUS_SM,
            **kwargs,
        )
        self.conversation = conversation
        self.on_select = on_select
        self.on_rename = on_rename
        self.on_delete = on_delete
        self._selected = False

        self.grid_columnconfigure(0, weight=1)

        self.button = ctk.CTkButton(
            self,
            text=f"  {conversation.title}",
            anchor="w",
            height=32,
            corner_radius=Theme.RADIUS_SM,
            font=Theme.font(Theme.SIZE_BODY),
            fg_color="transparent",
            text_color=Theme.TEXT_PRIMARY,
            hover_color=Theme.HOVER,
            command=lambda: self.on_select(self.conversation.id),
        )
        self.button.grid(row=0, column=0, sticky="ew")

        self.menu_btn = ctk.CTkButton(
            self,
            text="⋯",
            width=26,
            height=26,
            corner_radius=Theme.RADIUS_SM,
            font=Theme.font(Theme.SIZE_BODY, weight="bold"),
            fg_color="transparent",
            hover_color=Theme.SEPARATOR,
            text_color=Theme.TEXT_MUTED,
            command=self._show_menu,
        )

        # Hover-reveal: track mouse enter/leave on the row and children
        for w in (self, self.button):
            w.bind("<Enter>", self._on_enter, add="+")
            w.bind("<Leave>", self._on_leave, add="+")
        self.menu_btn.bind("<Enter>", self._on_enter, add="+")
        self.menu_btn.bind("<Leave>", self._on_leave, add="+")
        self.bind("<Button-3>", lambda e: self._show_menu())
        self.button.bind("<Button-3>", lambda e: self._show_menu(), add="+")

    def _on_enter(self, _event=None):
        if not self.menu_btn.winfo_ismapped():
            self.menu_btn.grid(row=0, column=1, padx=(Theme.SPACE_XS, Theme.SPACE_XS))

    def _on_leave(self, _event=None):
        # Use after to debounce — check whether pointer is still inside row
        self.after(80, self._maybe_hide_menu)

    def _maybe_hide_menu(self):
        try:
            x, y = self.winfo_pointerxy()
            widget = self.winfo_containing(x, y)
            if widget is None or not self._is_descendant(widget):
                self.menu_btn.grid_forget()
        except Exception:
            self.menu_btn.grid_forget()

    def _is_descendant(self, widget) -> bool:
        cur = widget
        while cur is not None:
            if cur is self:
                return True
            cur = getattr(cur, "master", None)
        return False

    def _show_menu(self):
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(
            label="Rename",
            command=lambda: self.on_rename(self.conversation.id, self.conversation.title),
        )
        menu.add_separator()
        menu.add_command(
            label="Delete",
            command=lambda: self.on_delete(self.conversation.id, self.conversation.title),
        )
        try:
            x = self.menu_btn.winfo_rootx() if self.menu_btn.winfo_ismapped() else self.winfo_rootx() + self.winfo_width() - 30
            y = self.winfo_rooty() + self.winfo_height()
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def set_selected(self, selected: bool):
        self._selected = selected
        if selected:
            self.button.configure(
                fg_color=Theme.SELECTED,
                text_color=Theme.ACCENT_USER,
                font=Theme.font(Theme.SIZE_BODY, weight="bold"),
            )
        else:
            self.button.configure(
                fg_color="transparent",
                text_color=Theme.TEXT_PRIMARY,
                font=Theme.font(Theme.SIZE_BODY),
            )
