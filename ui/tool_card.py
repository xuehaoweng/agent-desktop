import customtkinter as ctk
import json
from .theme import Theme


class ToolCallCard(ctk.CTkFrame):
    def __init__(self, master, tool_name: str, arguments: dict, **kwargs):
        super().__init__(
            master,
            fg_color=Theme.BG_TOOL_CARD,
            corner_radius=Theme.RADIUS_LG,
            border_width=1,
            border_color=Theme.ACCENT_TOOL,
            **kwargs,
        )

        # Header — tool name + status pill
        header_row = ctk.CTkFrame(self, fg_color="transparent")
        header_row.pack(
            fill="x",
            padx=Theme.SPACE_MD,
            pady=(Theme.SPACE_SM, Theme.SPACE_XS),
        )

        self.header = ctk.CTkLabel(
            header_row,
            text=f"🔧  {tool_name}",
            font=Theme.font(Theme.SIZE_BODY, weight="bold"),
            text_color=Theme.ACCENT_TOOL,
            anchor="w",
        )
        self.header.pack(side="left")

        self.status_pill = ctk.CTkLabel(
            header_row,
            text="● running",
            font=Theme.font(Theme.SIZE_TINY, weight="bold"),
            text_color=Theme.ACCENT_TOOL,
        )
        self.status_pill.pack(side="right")

        # Arguments block
        args_text = json.dumps(arguments, ensure_ascii=False, indent=2)
        args_label = ctk.CTkLabel(
            self,
            text="Arguments",
            font=Theme.font(Theme.SIZE_TINY, weight="bold"),
            text_color=Theme.TEXT_MUTED,
            anchor="w",
        )
        args_label.pack(
            fill="x",
            padx=Theme.SPACE_MD,
            pady=(Theme.SPACE_XS, 0),
        )

        self.args_box = ctk.CTkTextbox(
            self,
            wrap="word",
            height=20,
            font=Theme.code_font(Theme.SIZE_SMALL),
            fg_color=Theme.BG_INPUT,
            text_color=Theme.TEXT_PRIMARY,
            border_width=0,
            activate_scrollbars=False,
        )
        self.args_box.pack(
            fill="x",
            padx=Theme.SPACE_MD,
            pady=(Theme.SPACE_XS, Theme.SPACE_SM),
        )
        self.args_box.insert("0.0", args_text)
        self.args_box.configure(state="disabled")
        self._adjust_height(self.args_box, args_text, max_h=180)

        # Result block (created on demand to keep card compact while running)
        self.result_label = None
        self.result_box = None

    def set_result(self, result: str):
        self.status_pill.configure(text="✓ done", text_color=Theme.ACCENT_SYSTEM)

        if self.result_label is None:
            self.result_label = ctk.CTkLabel(
                self,
                text="Result",
                font=Theme.font(Theme.SIZE_TINY, weight="bold"),
                text_color=Theme.TEXT_MUTED,
                anchor="w",
            )
            self.result_label.pack(
                fill="x",
                padx=Theme.SPACE_MD,
                pady=(Theme.SPACE_XS, 0),
            )

            self.result_box = ctk.CTkTextbox(
                self,
                wrap="word",
                height=22,
                font=Theme.code_font(Theme.SIZE_SMALL),
                fg_color=Theme.BG_INPUT,
                text_color=Theme.TEXT_PRIMARY,
                border_width=0,
                activate_scrollbars=False,
            )
            self.result_box.pack(
                fill="x",
                padx=Theme.SPACE_MD,
                pady=(Theme.SPACE_XS, Theme.SPACE_SM),
            )

        self.result_box.configure(state="normal")
        self.result_box.delete("0.0", "end")
        self.result_box.insert("0.0", str(result))
        self.result_box.configure(state="disabled")
        self._adjust_height(self.result_box, str(result), max_h=240)

    def _adjust_height(self, box: ctk.CTkTextbox, text: str, max_h: int = 200):
        lines = text.count("\n") + 1
        extra = max(0, (len(text) - lines * 80) // 80)
        box.configure(height=max(22, min((lines + extra) * 18 + 8, max_h)))
