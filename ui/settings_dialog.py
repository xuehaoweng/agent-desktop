import customtkinter as ctk
from typing import Callable
from .theme import Theme


class SettingsDialog(ctk.CTkToplevel):
    def __init__(
        self, master, config: dict, on_save: Callable[[dict], None], **kwargs
    ):
        super().__init__(master, **kwargs)
        self.config = config.copy()
        self.on_save = on_save

        self.title("Settings")
        self.geometry("560x620")
        self.minsize(520, 520)
        self.configure(fg_color=Theme.BG_MAIN)
        self.transient(master)
        self.after(50, self.grab_set)

        self._build_ui()
        self._load_values()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------- UI ----------

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Title header
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.grid(
            row=0, column=0, sticky="ew",
            padx=Theme.SPACE_LG, pady=(Theme.SPACE_LG, Theme.SPACE_SM),
        )

        ctk.CTkLabel(
            title_frame,
            text="Settings",
            font=Theme.font(Theme.SIZE_HEADER + 4, weight="bold"),
            text_color=Theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(side="left")

        # Scrollable body
        scroll = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=Theme.BORDER,
            scrollbar_button_hover_color=Theme.TEXT_MUTED,
        )
        scroll.grid(
            row=1, column=0, sticky="nsew",
            padx=Theme.SPACE_LG, pady=(0, Theme.SPACE_SM),
        )

        # Section: Connection
        self._section(scroll, "Connection")

        self.api_base = self._field(
            scroll,
            label="API Base URL",
            placeholder="http://localhost:11434/v1",
        )
        self.api_key = self._field(
            scroll,
            label="API Key",
            placeholder="sk-...",
            show="•",
        )
        self.model = self._field(
            scroll,
            label="Model",
            placeholder="llama3",
        )

        # Section: Generation
        self._section(scroll, "Generation")

        # Temperature
        self._label(scroll, "Temperature")
        temp_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        temp_frame.pack(fill="x", pady=(Theme.SPACE_XS, Theme.SPACE_SM))
        self.temp_slider = ctk.CTkSlider(
            temp_frame,
            from_=0,
            to=2,
            number_of_steps=20,
            progress_color=Theme.ACCENT_USER,
            button_color=Theme.ACCENT_USER,
            button_hover_color=("#1D4ED8", "#3B82F6"),
            command=self._on_temp_change,
        )
        self.temp_slider.pack(side="left", fill="x", expand=True)
        self.temp_label = ctk.CTkLabel(
            temp_frame,
            text="0.7",
            width=44,
            font=Theme.font(Theme.SIZE_BODY, weight="bold"),
            text_color=Theme.ACCENT_USER,
        )
        self.temp_label.pack(side="right", padx=(Theme.SPACE_SM, 0))

        # Section: Behavior
        self._section(scroll, "Behavior")

        self.mock_check = ctk.CTkCheckBox(
            scroll,
            text="Use Mock Stream (for UI testing)",
            font=Theme.font(Theme.SIZE_BODY),
            text_color=Theme.TEXT_PRIMARY,
            fg_color=Theme.ACCENT_USER,
            hover_color=("#1D4ED8", "#3B82F6"),
            border_color=Theme.BORDER,
            corner_radius=Theme.RADIUS_SM,
        )
        self.mock_check.pack(anchor="w", pady=(Theme.SPACE_XS, Theme.SPACE_SM))

        self.tools_check = ctk.CTkCheckBox(
            scroll,
            text="Enable Tools (calculator, clipboard, time)",
            font=Theme.font(Theme.SIZE_BODY),
            text_color=Theme.TEXT_PRIMARY,
            fg_color=Theme.ACCENT_USER,
            hover_color=("#1D4ED8", "#3B82F6"),
            border_color=Theme.BORDER,
            corner_radius=Theme.RADIUS_SM,
        )
        self.tools_check.pack(anchor="w", pady=(0, Theme.SPACE_SM))

        # Section: Appearance
        self._section(scroll, "Appearance")
        self._label(scroll, "Theme")
        self.appearance_menu = ctk.CTkOptionMenu(
            scroll,
            values=["System", "Light", "Dark"],
            font=Theme.font(Theme.SIZE_BODY),
            fg_color=Theme.BG_INPUT,
            button_color=Theme.ACCENT_USER,
            button_hover_color=("#1D4ED8", "#3B82F6"),
            text_color=Theme.TEXT_PRIMARY,
            dropdown_fg_color=Theme.BG_SIDEBAR,
            dropdown_text_color=Theme.TEXT_PRIMARY,
            dropdown_hover_color=Theme.HOVER,
            corner_radius=Theme.RADIUS_MD,
        )
        self.appearance_menu.pack(fill="x", pady=(Theme.SPACE_XS, Theme.SPACE_SM))

        # Hints
        hint = ctk.CTkLabel(
            scroll,
            text=(
                "Provider examples:\n"
                "  • Ollama        http://localhost:11434/v1\n"
                "  • OpenAI        https://api.openai.com/v1\n"
                "  • DeepSeek      https://api.deepseek.com/v1"
            ),
            font=Theme.font(Theme.SIZE_SMALL),
            text_color=Theme.TEXT_MUTED,
            justify="left",
            anchor="w",
        )
        hint.pack(anchor="w", pady=(Theme.SPACE_MD, Theme.SPACE_SM))

        # Footer buttons
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(
            row=2, column=0, sticky="ew",
            padx=Theme.SPACE_LG, pady=(Theme.SPACE_SM, Theme.SPACE_LG),
        )

        self.cancel_btn = ctk.CTkButton(
            footer,
            text="Cancel",
            command=self._on_close,
            height=36,
            width=96,
            corner_radius=Theme.RADIUS_MD,
            font=Theme.font(Theme.SIZE_BODY),
            fg_color="transparent",
            hover_color=Theme.HOVER,
            text_color=Theme.TEXT_SECONDARY,
            border_width=1,
            border_color=Theme.BORDER,
        )
        self.cancel_btn.pack(side="right", padx=(Theme.SPACE_SM, 0))

        self.save_btn = ctk.CTkButton(
            footer,
            text="Save",
            command=self._save,
            height=36,
            width=96,
            corner_radius=Theme.RADIUS_MD,
            font=Theme.font(Theme.SIZE_BODY, weight="bold"),
            fg_color=Theme.ACCENT_USER,
            hover_color=("#1D4ED8", "#3B82F6"),
            text_color=("#FFFFFF", "#FFFFFF"),
        )
        self.save_btn.pack(side="right")

    # ---------- Helpers ----------

    def _section(self, parent, label: str):
        ctk.CTkLabel(
            parent,
            text=label.upper(),
            font=Theme.font(Theme.SIZE_TINY, weight="bold"),
            text_color=Theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(Theme.SPACE_MD, Theme.SPACE_XS))

    def _label(self, parent, label: str):
        ctk.CTkLabel(
            parent,
            text=label,
            font=Theme.font(Theme.SIZE_SMALL, weight="bold"),
            text_color=Theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", pady=(Theme.SPACE_XS, 0))

    def _field(self, parent, label: str, placeholder: str = "", show: str = ""):
        self._label(parent, label)
        entry = ctk.CTkEntry(
            parent,
            placeholder_text=placeholder,
            height=34,
            corner_radius=Theme.RADIUS_MD,
            font=Theme.font(Theme.SIZE_BODY),
            fg_color=Theme.BG_INPUT,
            text_color=Theme.TEXT_PRIMARY,
            placeholder_text_color=Theme.TEXT_MUTED,
            border_width=1,
            border_color=Theme.BORDER,
        )
        if show:
            entry.configure(show=show)
        entry.pack(fill="x", pady=(Theme.SPACE_XS, Theme.SPACE_SM))
        return entry

    # ---------- Logic ----------

    def _on_temp_change(self, value):
        self.temp_label.configure(text=f"{value:.1f}")

    def _load_values(self):
        self.api_base.insert(0, self.config.get("api_base", ""))
        self.api_key.insert(0, self.config.get("api_key", ""))
        self.model.insert(0, self.config.get("model", ""))
        temp = self.config.get("temperature", 0.7)
        self.temp_slider.set(temp)
        self.temp_label.configure(text=f"{temp:.1f}")
        if self.config.get("use_mock", True):
            self.mock_check.select()
        else:
            self.mock_check.deselect()
        if self.config.get("enable_tools", False):
            self.tools_check.select()
        else:
            self.tools_check.deselect()
        self.appearance_menu.set(self.config.get("appearance_mode", "System"))

    def _save(self):
        self.config["api_base"] = self.api_base.get().strip()
        self.config["api_key"] = self.api_key.get().strip()
        self.config["model"] = self.model.get().strip()
        self.config["temperature"] = round(self.temp_slider.get(), 1)
        self.config["use_mock"] = bool(self.mock_check.get())
        self.config["enable_tools"] = bool(self.tools_check.get())
        self.config["appearance_mode"] = self.appearance_menu.get()
        self.on_save(self.config)
        self.destroy()

    def _on_close(self):
        self.destroy()
