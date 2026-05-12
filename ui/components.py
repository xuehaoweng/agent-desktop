import re
import customtkinter as ctk
from .theme import Theme


class CodeBlock(ctk.CTkFrame):
    def __init__(self, master, code: str, language: str = "", **kwargs):
        super().__init__(
            master,
            fg_color=Theme.BG_CODE,
            corner_radius=Theme.RADIUS_MD,
            **kwargs,
        )

        header = ctk.CTkFrame(self, fg_color="transparent", height=28)
        header.pack(fill="x", padx=Theme.SPACE_MD, pady=(Theme.SPACE_SM, 0))
        header.pack_propagate(False)

        lang = language or "code"
        ctk.CTkLabel(
            header,
            text=lang,
            font=Theme.font(Theme.SIZE_TINY, weight="bold"),
            text_color=Theme.TEXT_MUTED,
        ).pack(side="left")

        self.copy_btn = ctk.CTkButton(
            header,
            text="⧉ Copy",
            width=64,
            height=24,
            corner_radius=Theme.RADIUS_SM,
            font=Theme.font(Theme.SIZE_TINY),
            fg_color="transparent",
            hover_color=("#2D2D2D", "#222222"),
            text_color=Theme.TEXT_SECONDARY,
            border_width=1,
            border_color=Theme.TEXT_MUTED,
            command=self._copy,
        )
        self.copy_btn.pack(side="right")

        self._code = code
        self.code_box = ctk.CTkTextbox(
            self,
            wrap="none",
            font=Theme.code_font(),
            fg_color="transparent",
            text_color=Theme.TEXT_CODE,
            height=20,
            activate_scrollbars=False,
        )
        self.code_box.pack(
            fill="both",
            expand=True,
            padx=Theme.SPACE_MD,
            pady=(Theme.SPACE_XS, Theme.SPACE_SM),
        )
        self.code_box.insert("0.0", code)
        self.code_box.configure(state="disabled")
        self._adjust_height(code)

    def _copy(self):
        try:
            import pyperclip
            pyperclip.copy(self._code)
            original = self.copy_btn.cget("text")
            self.copy_btn.configure(text="✓ Copied")
            self.after(1200, lambda: self.copy_btn.configure(text=original))
        except Exception:
            pass

    def _adjust_height(self, text: str):
        lines = text.count("\n") + 1
        new_height = max(24, min(lines * 18 + 8, 420))
        self.code_box.configure(height=new_height)


class MessageBubble(ctk.CTkFrame):
    def __init__(
        self, master, role: str, text: str = "", reasoning: str = "", **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.role = role

        # Choose role-specific styling
        role_styles = {
            "user": {
                "bg": Theme.BG_USER_BUBBLE,
                "accent": Theme.ACCENT_USER,
                "header": "You",
                "border": False,
            },
            "assistant": {
                "bg": Theme.BG_ASSISTANT_BUBBLE,
                "accent": Theme.ACCENT_ASSISTANT,
                "header": "Assistant",
                "border": True,
            },
            "tool": {
                "bg": Theme.BG_TOOL_CARD,
                "accent": Theme.ACCENT_TOOL,
                "header": "Tool",
                "border": False,
            },
            "system": {
                "bg": Theme.BG_ASSISTANT_BUBBLE,
                "accent": Theme.ACCENT_SYSTEM,
                "header": "System",
                "border": True,
            },
        }
        style = role_styles.get(role, role_styles["assistant"])
        self._accent = style["accent"]

        # Bubble container card
        self.bubble = ctk.CTkFrame(
            self,
            fg_color=style["bg"],
            corner_radius=Theme.RADIUS_LG,
            border_width=1 if style["border"] else 0,
            border_color=Theme.BORDER,
        )
        if role == "user":
            self.bubble.pack(anchor="e", fill="none")
        else:
            self.bubble.pack(anchor="w", fill="x")

        # Header row
        self.header = ctk.CTkLabel(
            self.bubble,
            text=style["header"],
            font=Theme.font(Theme.SIZE_SMALL, weight="bold"),
            text_color=style["accent"],
        )
        self.header.pack(
            anchor="w",
            padx=Theme.SPACE_MD,
            pady=(Theme.SPACE_SM, 0),
        )

        # Content container — created before reasoning so `before=` anchoring works
        self.content_frame = ctk.CTkFrame(self.bubble, fg_color="transparent")
        self.content_frame.pack(
            fill="x",
            expand=False,
            padx=Theme.SPACE_MD,
            pady=(Theme.SPACE_XS, Theme.SPACE_MD),
        )

        # Reasoning area (packed above content via `before=self.content_frame`)
        self.reasoning_frame = None
        self.reasoning_text = None
        self.reasoning_collapsed = False
        if reasoning and role == "assistant":
            self._add_reasoning_area(reasoning)

        self._raw_text = text
        self._stream_box = None

        if text:
            self._ensure_stream_box()
            self._stream_box.insert("0.0", text)
            self._stream_box.configure(state="disabled")
            self._adjust_stream_height(text)

        # Action toolbar (hover-revealed)
        self.actions_frame = ctk.CTkFrame(self.bubble, fg_color="transparent")
        self._on_regenerate = None

        self.copy_btn = ctk.CTkButton(
            self.actions_frame,
            text="⧉  Copy",
            width=70,
            height=24,
            corner_radius=Theme.RADIUS_SM,
            font=Theme.font(Theme.SIZE_TINY),
            fg_color="transparent",
            hover_color=Theme.HOVER,
            text_color=Theme.TEXT_SECONDARY,
            border_width=1,
            border_color=Theme.BORDER,
            command=self._copy_text,
        )
        self.copy_btn.pack(side="left", padx=(0, Theme.SPACE_XS))

        self.regen_btn = ctk.CTkButton(
            self.actions_frame,
            text="↻  Regenerate",
            width=100,
            height=24,
            corner_radius=Theme.RADIUS_SM,
            font=Theme.font(Theme.SIZE_TINY),
            fg_color="transparent",
            hover_color=Theme.HOVER,
            text_color=Theme.TEXT_SECONDARY,
            border_width=1,
            border_color=Theme.BORDER,
            command=self._handle_regenerate,
        )
        # regen_btn is only packed when a callback is set

        # Hover-reveal wiring
        self._hover_widgets = [self.bubble, self.header, self.content_frame]
        for w in self._hover_widgets:
            w.bind("<Enter>", self._on_hover_enter, add="+")
            w.bind("<Leave>", self._on_hover_leave, add="+")
        self.actions_frame.bind("<Enter>", self._on_hover_enter, add="+")
        self.actions_frame.bind("<Leave>", self._on_hover_leave, add="+")

    def set_regenerate_handler(self, handler):
        """Enable the Regenerate button with the given callback."""
        self._on_regenerate = handler
        if handler and not self.regen_btn.winfo_ismapped():
            self.regen_btn.pack(side="left")

    def _handle_regenerate(self):
        if self._on_regenerate:
            self._on_regenerate()

    def _copy_text(self):
        try:
            import pyperclip
            pyperclip.copy(self._raw_text or "")
            self.copy_btn.configure(text="✓  Copied")
            self.after(1200, lambda: self.copy_btn.configure(text="⧉  Copy"))
        except Exception:
            pass

    def _on_hover_enter(self, _event=None):
        if not self.actions_frame.winfo_ismapped():
            self.actions_frame.pack(
                fill="x",
                padx=Theme.SPACE_MD,
                pady=(0, Theme.SPACE_SM),
            )

    def _on_hover_leave(self, _event=None):
        self.after(120, self._maybe_hide_actions)

    def _maybe_hide_actions(self):
        try:
            x, y = self.winfo_pointerxy()
            widget = self.winfo_containing(x, y)
            if widget is None or not self._is_descendant(widget):
                self.actions_frame.pack_forget()
        except Exception:
            self.actions_frame.pack_forget()

    def _is_descendant(self, widget) -> bool:
        cur = widget
        while cur is not None:
            if cur is self or cur is self.bubble:
                return True
            cur = getattr(cur, "master", None)
        return False

    def _ensure_stream_box(self):
        if self._stream_box and self._stream_box.winfo_exists():
            return
        self._stream_box = ctk.CTkTextbox(
            self.content_frame,
            wrap="word",
            font=Theme.font(Theme.SIZE_BODY),
            fg_color="transparent",
            text_color=Theme.TEXT_PRIMARY,
            height=22,
            activate_scrollbars=False,
        )
        self._stream_box.pack(fill="x", expand=True)

    def _add_reasoning_area(self, text: str):
        self.reasoning_frame = ctk.CTkFrame(
            self.bubble,
            fg_color=Theme.BG_REASONING,
            corner_radius=Theme.RADIUS_MD,
            border_width=1,
            border_color=Theme.BORDER,
        )
        self.reasoning_frame.pack(
            fill="x",
            padx=Theme.SPACE_MD,
            pady=(Theme.SPACE_XS, Theme.SPACE_XS),
            before=self.content_frame,
        )

        self.reasoning_header = ctk.CTkLabel(
            self.reasoning_frame,
            text="▼  Thinking",
            font=Theme.font(Theme.SIZE_SMALL, weight="bold"),
            text_color=Theme.TEXT_SECONDARY,
            cursor="hand2",
        )
        self.reasoning_header.pack(
            anchor="w",
            padx=Theme.SPACE_SM,
            pady=(Theme.SPACE_XS, 0),
        )
        self.reasoning_header.bind("<Button-1>", self._toggle_reasoning)

        self.reasoning_text = ctk.CTkTextbox(
            self.reasoning_frame,
            wrap="word",
            font=Theme.font(Theme.SIZE_SMALL, slant="italic"),
            fg_color="transparent",
            text_color=Theme.TEXT_REASONING,
            height=20,
            activate_scrollbars=False,
        )
        self.reasoning_text.pack(
            fill="x",
            padx=Theme.SPACE_SM,
            pady=(Theme.SPACE_XS, Theme.SPACE_SM),
        )
        self.reasoning_text.insert("0.0", text)
        self.reasoning_text.configure(state="disabled")
        self._adjust_reasoning_height(text)

    def _toggle_reasoning(self, event=None):
        if not self.reasoning_text:
            return
        if self.reasoning_collapsed:
            self.reasoning_text.pack(
                fill="x",
                padx=Theme.SPACE_SM,
                pady=(Theme.SPACE_XS, Theme.SPACE_SM),
            )
            self.reasoning_header.configure(text="▼  Thinking")
        else:
            self.reasoning_text.pack_forget()
            self.reasoning_header.configure(text="▶  Thinking (collapsed)")
        self.reasoning_collapsed = not self.reasoning_collapsed

    def append_reasoning(self, text: str):
        if not self.reasoning_text:
            self._add_reasoning_area("")
        self.reasoning_text.configure(state="normal")
        self.reasoning_text.insert("end", text)
        self.reasoning_text.configure(state="disabled")
        self._adjust_reasoning_height(self.reasoning_text.get("0.0", "end"))

    def append_text(self, text: str):
        self._raw_text += text
        self._ensure_stream_box()
        self._stream_box.configure(state="normal")
        self._stream_box.insert("end", text)
        self._stream_box.configure(state="disabled")
        self._adjust_stream_height(self._raw_text)

    def set_text(self, text: str):
        self._raw_text = text
        self._format_content()

    def format_message(self):
        """Render markdown code blocks after streaming completes."""
        if self._raw_text:
            self._format_content()

    def _format_content(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        self._stream_box = None

        text = self._raw_text.strip("\n")
        if not text:
            return

        parts = re.split(r"(```[\w]*\n.*?```)", text, flags=re.DOTALL)

        for part in parts:
            part = part.strip("\n")
            if not part:
                continue
            if part.startswith("```") and part.endswith("```"):
                lines = part.split("\n")
                lang = lines[0][3:].strip()
                code = "\n".join(lines[1:-1])
                CodeBlock(self.content_frame, code, language=lang).pack(
                    fill="x", pady=(Theme.SPACE_XS, Theme.SPACE_XS)
                )
            else:
                tb = ctk.CTkTextbox(
                    self.content_frame,
                    wrap="word",
                    font=Theme.font(Theme.SIZE_BODY),
                    fg_color="transparent",
                    text_color=Theme.TEXT_PRIMARY,
                    height=22,
                    activate_scrollbars=False,
                )
                tb.pack(fill="x", pady=(2, 2))
                tb.insert("0.0", part)
                tb.configure(state="disabled")
                self._adjust_tb_height(tb, part)

    def _adjust_stream_height(self, text: str):
        if self._stream_box:
            lines = text.count("\n") + 1
            # Account for wrapping — rough estimate
            extra = max(0, (len(text) - lines * 80) // 80)
            self._stream_box.configure(height=max(22, min((lines + extra) * 22, 800)))

    def _adjust_tb_height(self, tb: ctk.CTkTextbox, text: str):
        lines = text.count("\n") + 1
        extra = max(0, (len(text) - lines * 80) // 80)
        tb.configure(height=max(22, min((lines + extra) * 22, 800)))

    def _adjust_reasoning_height(self, text: str):
        lines = text.count("\n") + 1
        extra = max(0, (len(text) - lines * 90) // 90)
        self.reasoning_text.configure(height=max(20, min((lines + extra) * 18, 360)))
