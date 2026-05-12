# agent-desktop

A lightweight Windows desktop AI chat client built with Python + [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter). Talks to any OpenAI-compatible endpoint — Ollama, OpenAI, DeepSeek, Qwen, etc. — with streaming, tool calls, and a clean light/dark UI.

> Single-user, local-first. Conversations live in SQLite under `~/.ai-agent/`. No telemetry, no accounts, no server.

---

## Features

- **OpenAI-compatible streaming chat** — works with Ollama, OpenAI, DeepSeek, Qwen, and anything else that speaks `/v1/chat/completions`.
- **Thinking + answer split** — renders the reasoning trace (`reasoning_content` field or `<think>...</think>` tags) in a collapsible panel above the final answer.
- **Tool calls** — a small built-in tool registry (time, calculator, clipboard read/write) with visual tool-call cards that flip from `● running` to `✓ done`.
- **Markdown rendering** — code blocks get a dark background, language tag, and one-click copy.
- **Conversation management** — auto-titled from the first message; rename, delete, and switch via the sidebar.
- **Message actions** — hover any bubble for Copy; hover the last assistant reply for Regenerate.
- **Stop generation** — the Send button morphs into a red Stop button while streaming.
- **Mock mode** — flip a switch in Settings to drive the UI without any backend, useful for theming/testing.
- **Themed light / dark / system** modes via a unified design-token system in `ui/theme.py`.

---

## Quickstart

Requires **Python 3.10+** on Windows (the only platform tested; should work on macOS/Linux with minor tk tweaks).

```bash
git clone git@github.com:xuehaoweng/agent-desktop.git
cd agent-desktop

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt

python main.py
```

First launch opens with **Mock mode** on. Open `⚙ Settings`, point it at your provider, and uncheck "Use Mock Stream".

---

## Configuration

Settings live in `~/.ai-agent/config.json` (created on first save).

| Field | Default | Notes |
|---|---|---|
| `api_base` | `http://localhost:11434/v1` | OpenAI-compatible base URL |
| `api_key` | `""` | Sent as `Authorization: Bearer ...` when present |
| `model` | `llama3` | Whatever your provider serves |
| `temperature` | `0.7` | 0–2, slider in Settings |
| `use_mock` | `true` | Replay a canned stream for UI work |
| `enable_tools` | `false` | Turn on the tool-call pipeline |
| `appearance_mode` | `System` | `System` / `Light` / `Dark` |

### Provider examples

```text
Ollama       http://localhost:11434/v1
OpenAI       https://api.openai.com/v1
DeepSeek     https://api.deepseek.com/v1
SiliconFlow  https://api.siliconflow.cn/v1
```

For local Ollama you can leave `api_key` empty. For hosted providers, paste your key into the API Key field — it's stored only on your machine.

---

## Built-in tools

Tools live in `tools/builtin.py` and register via a decorator. When **Enable Tools** is on, the model can call them and the UI renders a tool card per call.

| Tool | What it does |
|---|---|
| `get_current_time` | Returns local time |
| `calculator` | Safe-evals a basic math expression |
| `read_clipboard` | Reads the system clipboard |
| `write_clipboard` | Writes text to the clipboard |

### Adding your own tool

```python
# tools/builtin.py
from .registry import registry

@registry.register(
    name="echo",
    description="Echo back the input text.",
    parameters={
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    },
)
def echo(text: str) -> str:
    return text
```

That's it — the next request with `enable_tools=true` will expose it to the model.

---

## Keyboard shortcuts

| Key | Action |
|---|---|
| `Enter` | Send |
| `Shift + Enter` | Newline in the composer |
| `Ctrl + Shift + V` | Paste clipboard contents into the composer and send |
| `Esc` (in dialogs) | Cancel |
| `Enter` (in dialogs) | Confirm |

---

## Project layout

```
agent-desktop/
├── main.py                     # Entry point
├── config.py                   # Config + paths
├── requirements.txt
├── api/
│   ├── client.py               # LLMClient — streaming + tool calls + <think> parser
│   └── streamer.py             # StreamRunner — async-in-thread bridge with cancel handle
├── models/
│   ├── conversation.py         # Conversation + Message dataclasses
│   └── database.py             # SQLite persistence
├── tools/
│   ├── registry.py             # @registry.register decorator
│   ├── builtin.py              # bundled tools
│   └── executor.py             # tool dispatch
└── ui/
    ├── app.py                  # Main App window + pipeline
    ├── theme.py                # Design tokens (colors, fonts, spacing)
    ├── sidebar.py              # Conversation list + actions
    ├── chat_view.py            # Scroll area + composer + Send/Stop
    ├── components.py           # MessageBubble + CodeBlock
    ├── tool_card.py            # Tool call card
    ├── settings_dialog.py
    └── dialogs.py              # Rename/Confirm dialogs
```

---

## Architecture notes

- **Async on a worker thread.** `StreamRunner` boots a dedicated event loop in a daemon thread and runs the chat pipeline there. Tk widgets are touched only from the main thread via `self.after(0, ...)`.
- **Typed chunk events.** The pipeline yields `{"type": "...", "data": ...}` dicts — `status`, `reasoning`, `content`, `tool_call`, `tool_result`, `error`. Both real and mock flows produce the same shape, so the UI doesn't branch on backend.
- **Stateful `<think>` parser.** `ThinkParser` in `api/client.py` handles `<think>` tags split across SSE chunks; it also forwards native `reasoning_content` from DeepSeek-style providers without modification.
- **Cancellable streams.** `StreamRunner.run_async` returns a `StreamHandle` with a cancel flag *and* `Future.cancel()`; the Stop button uses it. Partial output is still persisted.
- **Lazy markdown.** During streaming the assistant bubble is a single textbox; after the stream completes, the raw text is split on ` ``` ` and code blocks are swapped in as `CodeBlock` widgets. Keeps the chunk path simple, defers parsing complexity to one pass.

---

## Roadmap

Done:
- [x] Streaming chat with reasoning + tool calls
- [x] Conversation list with rename / delete
- [x] Stop generation + regenerate last reply
- [x] Light/Dark theming
- [x] Markdown code blocks with copy

Maybe next:
- [ ] Per-conversation system prompt + persona presets
- [ ] Multi-round agentic tool loop (currently single round)
- [ ] Full-text search across conversations
- [ ] Export conversation to Markdown / JSON
- [ ] File attachments + image paste for vision models

PRs welcome — see Contributing.

---

## Contributing

The codebase is small and intentionally framework-light. A few guidelines:

- One feature per PR. Keep the diff readable.
- Match the existing style — `Theme` tokens for any new UI, async generators for any new chunk source.
- Don't add backend-specific branches in the UI. Anything provider-specific belongs behind the chunk-dict contract in `api/client.py`.
- Tests are not set up yet; a manual run-through of mock mode + at least one real provider is the bar.

---

## License

MIT. See [`LICENSE`](LICENSE) (add one before publishing if it isn't there yet).

---

## Acknowledgements

Built on [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), [aiohttp](https://docs.aiohttp.org), [pyperclip](https://pypi.org/project/pyperclip/), and [Pygments](https://pygments.org/).
