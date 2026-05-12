import json
import customtkinter as ctk
from .sidebar import Sidebar
from .chat_view import ChatView
from .settings_dialog import SettingsDialog
from .tool_card import ToolCallCard
from .theme import Theme
from api.client import LLMClient
from api.streamer import StreamRunner
from models.database import Database
from tools import registry, execute_tool
from config import ensure_dirs, DB_PATH, load_config, save_config, DEFAULT_CONFIG


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AI Agent")
        self.geometry("1240x820")
        self.minsize(880, 600)

        ensure_dirs()
        self.cfg = load_config()
        Theme.apply_appearance(mode=self.cfg.get("appearance_mode", "System"))
        self.configure(fg_color=Theme.BG_MAIN)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.db = Database(DB_PATH)
        self.llm = LLMClient(
            base_url=self.cfg.get("api_base", DEFAULT_CONFIG["api_base"]),
            api_key=self.cfg.get("api_key", ""),
            model=self.cfg.get("model", DEFAULT_CONFIG["model"]),
        )
        self.streamer = StreamRunner()
        self.streamer.start()

        self.current_conversation_id: int | None = None
        self.current_assistant_bubble = None
        self.current_tool_cards: list[ToolCallCard] = []
        self._active_stream = None

        self._setup_ui()
        self._load_sidebar()

        if not self.db.get_conversations():
            self._new_chat()
        else:
            first = self.db.get_conversations()[0]
            self._load_chat(first.id)

    def _setup_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = Sidebar(
            self,
            on_new_chat=self._new_chat,
            on_select_chat=self._load_chat,
            on_settings=self._open_settings,
            on_rename_chat=self._rename_chat,
            on_delete_chat=self._delete_chat,
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 1))

        self.chat_view = ChatView(
            self, on_send=self._on_user_send, on_stop=self._stop_generation
        )
        self.chat_view.grid(row=0, column=1, sticky="nsew")

    def _open_settings(self):
        SettingsDialog(self, self.cfg, on_save=self._on_settings_save)

    def _on_settings_save(self, new_cfg: dict):
        save_config(new_cfg)
        self.cfg = new_cfg
        Theme.apply_appearance(mode=self.cfg.get("appearance_mode", "System"))
        self.llm = LLMClient(
            base_url=self.cfg.get("api_base", DEFAULT_CONFIG["api_base"]),
            api_key=self.cfg.get("api_key", ""),
            model=self.cfg.get("model", DEFAULT_CONFIG["model"]),
        )

    def _load_sidebar(self):
        convs = self.db.get_conversations()
        self.sidebar.load_conversations(convs)

    def _rename_chat(self, chat_id: int, new_title: str):
        self.db.update_conversation_title(chat_id, new_title)
        self._load_sidebar()
        if self.current_conversation_id is not None:
            self.sidebar.set_active(self.current_conversation_id)

    def _delete_chat(self, chat_id: int):
        self.db.delete_conversation(chat_id)
        remaining = self.db.get_conversations()
        if chat_id == self.current_conversation_id:
            if remaining:
                self._load_sidebar()
                self._load_chat(remaining[0].id)
            else:
                self.current_conversation_id = None
                self._new_chat()
        else:
            self._load_sidebar()
            if self.current_conversation_id is not None:
                self.sidebar.set_active(self.current_conversation_id)

    def _new_chat(self):
        cid = self.db.create_conversation()
        self.current_conversation_id = cid
        self._load_sidebar()
        self._clear_chat()
        self.sidebar.set_active(cid)

    def _load_chat(self, chat_id: int):
        self.current_conversation_id = chat_id
        self._clear_chat()
        messages = self.db.get_messages(chat_id)
        for msg in messages:
            reasoning = ""
            if msg.meta:
                try:
                    meta = json.loads(msg.meta)
                    reasoning = meta.get("reasoning", "")
                except Exception:
                    pass
            self.chat_view.add_message(msg.role, msg.content, reasoning=reasoning)
        self.sidebar.set_active(chat_id)
        self._wire_regenerate_on_last_assistant()

    def _wire_regenerate_on_last_assistant(self):
        last = None
        for b in self.chat_view.bubbles:
            if b.role == "assistant":
                last = b
        if last:
            last.set_regenerate_handler(self._regenerate_last)

    def _clear_chat(self):
        self.chat_view.bubbles.clear()
        for widget in self.chat_view.history_frame.winfo_children():
            widget.destroy()

    def _on_user_send(self, text: str):
        if not self.current_conversation_id:
            self._new_chat()

        print(
            f"[DEBUG] use_mock={self.cfg.get('use_mock')}, "
            f"enable_tools={self.cfg.get('enable_tools')}, "
            f"api_base={self.cfg.get('api_base')}, model={self.cfg.get('model')}"
        )

        self.db.add_message(self.current_conversation_id, "user", text)

        # Auto-title on first user message
        msgs = self.db.get_messages(self.current_conversation_id)
        if len(msgs) <= 1:
            title = text[:24] + "…" if len(text) > 24 else text
            self.db.update_conversation_title(self.current_conversation_id, title)
            self._load_sidebar()
            self.sidebar.set_active(self.current_conversation_id)

        self.chat_view.add_message("user", text)
        self._start_assistant_turn(text)

    def _regenerate_last(self):
        if not self.current_conversation_id:
            return
        if self._active_stream and not self._active_stream.done():
            return
        msgs = self.db.get_messages(self.current_conversation_id)
        last_user_text = None
        for m in reversed(msgs):
            if m.role == "user":
                last_user_text = m.content
                break
        if not last_user_text:
            return

        # Drop the last assistant message (DB + UI)
        self.db.delete_last_assistant_message(self.current_conversation_id)
        for i in range(len(self.chat_view.bubbles) - 1, -1, -1):
            if self.chat_view.bubbles[i].role == "assistant":
                bubble = self.chat_view.bubbles.pop(i)
                bubble.destroy()
                break

        self._start_assistant_turn(last_user_text)

    def _start_assistant_turn(self, user_text: str):
        """Kick off the assistant streaming pipeline for `user_text`.
        Caller is responsible for having persisted/displayed the user message."""
        self.chat_view.set_input_enabled(False)

        self.current_assistant_bubble = None
        self.current_tool_cards = []
        text_buffer = [""]
        reasoning_buffer = [""]

        def on_chunk(chunk: dict):
            self.after(0, lambda: _handle_chunk(chunk))

        def _handle_chunk(chunk: dict):
            ctype = chunk.get("type")
            data = chunk.get("data")

            if ctype == "status":
                self.chat_view.show_typing(data)
            elif ctype == "reasoning":
                if self.current_assistant_bubble is None:
                    self.chat_view.hide_typing()
                    self.current_assistant_bubble = self.chat_view.add_message(
                        "assistant", "", reasoning=""
                    )
                self.current_assistant_bubble.append_reasoning(data)
                reasoning_buffer[0] += data
                self.chat_view._scroll_to_bottom()
            elif ctype == "content":
                if self.current_assistant_bubble is None:
                    self.chat_view.hide_typing()
                    self.current_assistant_bubble = self.chat_view.add_message(
                        "assistant", "", reasoning=reasoning_buffer[0]
                    )
                self.current_assistant_bubble.append_text(data)
                text_buffer[0] += data
                self.chat_view._scroll_to_bottom()
            elif ctype == "tool_call":
                self.chat_view.hide_typing()
                card = ToolCallCard(
                    self.chat_view.history_frame, data["name"], data["arguments"]
                )
                card.pack(
                    fill="x",
                    padx=(Theme.SPACE_SM, Theme.SPACE_XL * 3),
                    pady=Theme.SPACE_SM,
                    anchor="w",
                )
                self.current_tool_cards.append(card)
                self.chat_view._scroll_to_bottom()
            elif ctype == "tool_result":
                if self.current_tool_cards:
                    self.current_tool_cards[-1].set_result(data["result"])
                self.chat_view._scroll_to_bottom()
            elif ctype == "error":
                if self.current_assistant_bubble is None:
                    self.chat_view.hide_typing()
                    self.current_assistant_bubble = self.chat_view.add_message(
                        "assistant", ""
                    )
                self.current_assistant_bubble.append_text(data)
                text_buffer[0] += data
                self.chat_view._scroll_to_bottom()

        def on_done():
            self.after(0, _finish)

        def _finish():
            self.chat_view.set_input_enabled(True)
            self._active_stream = None
            if self.current_assistant_bubble:
                self.current_assistant_bubble.format_message()
            if text_buffer[0] or reasoning_buffer[0]:
                meta = None
                if reasoning_buffer[0]:
                    meta = json.dumps(
                        {"reasoning": reasoning_buffer[0]}, ensure_ascii=False
                    )
                self.db.add_message(
                    self.current_conversation_id,
                    "assistant",
                    text_buffer[0],
                    meta=meta,
                )
                self._load_sidebar()
                self.sidebar.set_active(self.current_conversation_id)
            self._wire_regenerate_on_last_assistant()

        self._active_stream = self.streamer.run_async(
            self._chat_pipeline(user_text), on_chunk, on_done
        )

    def _stop_generation(self):
        if self._active_stream and not self._active_stream.done():
            self._active_stream.cancel()

    async def _chat_pipeline(self, text: str):
        if self.cfg.get("use_mock", True):
            async for chunk in self.llm.mock_stream(text):
                yield chunk
            return

        messages = self._build_messages()

        if not self.cfg.get("enable_tools", False):
            async for chunk in self.llm.chat_stream(
                messages, temperature=self.cfg.get("temperature", 0.7)
            ):
                yield chunk
            return

        # Tool-enabled flow
        yield {"type": "status", "data": "Thinking..."}

        tools = registry.get_definitions()
        result = await self.llm.chat_with_tools(
            messages, tools, temperature=self.cfg.get("temperature", 0.7)
        )

        if "error" in result:
            yield {"type": "error", "data": result["error"]}
            return

        if result.get("tool_calls"):
            yield {"type": "status", "data": "Calling tools..."}
            for tc in result["tool_calls"]:
                name = tc["function"]["name"]
                args = json.loads(tc["function"]["arguments"])
                yield {"type": "tool_call", "data": {"name": name, "arguments": args}}

                tool_result = await execute_tool(name, args)
                yield {
                    "type": "tool_result",
                    "data": {"name": name, "result": tool_result},
                }

                messages.append(
                    {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [tc],
                    }
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "name": name,
                        "content": tool_result,
                    }
                )

            yield {"type": "status", "data": "Generating response..."}

        async for chunk in self.llm.chat_stream(
            messages, temperature=self.cfg.get("temperature", 0.7)
        ):
            yield chunk

    def _build_messages(self) -> list:
        msgs = self.db.get_messages(self.current_conversation_id)
        return [
            {"role": m.role, "content": m.content}
            for m in msgs
            if m.role in ("user", "assistant", "system", "tool")
        ]

    def on_closing(self):
        self.streamer.stop()
        self.destroy()
