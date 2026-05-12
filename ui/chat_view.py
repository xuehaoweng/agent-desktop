import customtkinter as ctk
from .components import MessageBubble
from .theme import Theme


class ChatView(ctk.CTkFrame):
    def __init__(self, master, on_send: callable, on_stop: callable = None, **kwargs):
        super().__init__(master, fg_color=Theme.BG_MAIN, corner_radius=0, **kwargs)
        self.on_send = on_send
        self.on_stop = on_stop
        self.bubbles: list[MessageBubble] = []
        self._streaming = False
        self._setup_ui()

    def _setup_ui(self):
        # Conversation area
        self.history_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=Theme.BORDER,
            scrollbar_button_hover_color=Theme.TEXT_MUTED,
        )
        self.history_frame.pack(
            fill="both",
            expand=True,
            padx=Theme.SPACE_LG,
            pady=(Theme.SPACE_LG, Theme.SPACE_SM),
        )

        # Composer container — rounded card
        composer = ctk.CTkFrame(
            self,
            fg_color=Theme.BG_INPUT,
            corner_radius=Theme.RADIUS_LG,
            border_width=1,
            border_color=Theme.BORDER,
        )
        composer.pack(
            fill="x",
            padx=Theme.SPACE_LG,
            pady=(0, Theme.SPACE_LG),
        )

        self.input_box = ctk.CTkTextbox(
            composer,
            height=72,
            wrap="word",
            font=Theme.font(Theme.SIZE_BODY),
            fg_color="transparent",
            text_color=Theme.TEXT_PRIMARY,
            border_width=0,
            scrollbar_button_color=Theme.BORDER,
        )
        self.input_box.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(Theme.SPACE_MD, Theme.SPACE_SM),
            pady=Theme.SPACE_SM,
        )
        self.input_box.bind("<Shift-Return>", self._insert_newline)
        self.input_box.bind("<Return>", self._on_send_shortcut)
        self.input_box.bind("<Control-Shift-V>", self._paste_and_send)
        self.input_box.bind("<FocusIn>", self._on_focus_in)
        self.input_box.bind("<FocusOut>", self._on_focus_out)
        self._composer = composer

        self.send_btn = ctk.CTkButton(
            composer,
            text="Send  ↵",
            width=88,
            height=40,
            corner_radius=Theme.RADIUS_MD,
            font=Theme.font(Theme.SIZE_BODY, weight="bold"),
            fg_color=Theme.ACCENT_USER,
            hover_color=("#1D4ED8", "#3B82F6"),
            text_color=("#FFFFFF", "#FFFFFF"),
            command=self._on_action_btn,
        )
        self.send_btn.pack(
            side="right",
            padx=(0, Theme.SPACE_SM),
            pady=Theme.SPACE_SM,
        )

        self._typing_indicator = None

    def _on_action_btn(self):
        if self._streaming:
            if self.on_stop:
                self.on_stop()
        else:
            self._send_message()

    def _on_focus_in(self, _event=None):
        self._composer.configure(border_color=Theme.BORDER_ACTIVE)

    def _on_focus_out(self, _event=None):
        self._composer.configure(border_color=Theme.BORDER)

    def _insert_newline(self, event):
        self.input_box.insert("insert", "\n")
        return "break"

    def _on_send_shortcut(self, event):
        self._send_message()
        return "break"

    def _send_message(self):
        text = self.input_box.get("0.0", "end").strip()
        if not text:
            return
        self.input_box.delete("0.0", "end")
        if self.on_send:
            self.on_send(text)

    def _paste_and_send(self, event=None):
        try:
            import pyperclip
            text = pyperclip.paste()
            if text and text.strip():
                self.input_box.delete("0.0", "end")
                self.input_box.insert("0.0", text)
                self._send_message()
        except Exception:
            pass
        return "break"

    def add_message(
        self, role: str, text: str = "", reasoning: str = ""
    ) -> MessageBubble:
        bubble = MessageBubble(
            self.history_frame, role=role, text=text, reasoning=reasoning
        )

        if role == "user":
            bubble.pack(
                fill="x",
                padx=(Theme.SPACE_XL * 3, Theme.SPACE_SM),
                pady=Theme.SPACE_SM,
                anchor="e",
            )
        else:
            bubble.pack(
                fill="x",
                padx=(Theme.SPACE_SM, Theme.SPACE_XL * 3),
                pady=Theme.SPACE_SM,
                anchor="w",
            )

        self.bubbles.append(bubble)
        self._scroll_to_bottom()
        return bubble

    def _scroll_to_bottom(self):
        self.history_frame.update_idletasks()
        canvas = self.history_frame._parent_canvas
        canvas.yview_moveto(1.0)

    def set_input_enabled(self, enabled: bool):
        """Toggle input affordances. When disabled, the send button becomes a stop button."""
        state = "normal" if enabled else "disabled"
        self.input_box.configure(state=state)
        self._streaming = not enabled
        if self._streaming:
            self.send_btn.configure(
                text="■  Stop",
                fg_color=("#DC2626", "#EF4444"),
                hover_color=("#B91C1C", "#DC2626"),
                state="normal",
            )
        else:
            self.send_btn.configure(
                text="Send  ↵",
                fg_color=Theme.ACCENT_USER,
                hover_color=("#1D4ED8", "#3B82F6"),
                state="normal",
            )

    def show_typing(self, text: str = "Thinking..."):
        if self._typing_indicator:
            self._typing_indicator.destroy()
        self._typing_indicator = ctk.CTkLabel(
            self.history_frame,
            text=f"· · ·  {text}",
            font=Theme.font(Theme.SIZE_SMALL, slant="italic"),
            text_color=Theme.TEXT_MUTED,
        )
        self._typing_indicator.pack(
            anchor="w",
            padx=Theme.SPACE_LG,
            pady=Theme.SPACE_SM,
        )
        self._scroll_to_bottom()

    def hide_typing(self):
        if self._typing_indicator:
            self._typing_indicator.destroy()
            self._typing_indicator = None
