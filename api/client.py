import asyncio
import aiohttp
import json
from typing import AsyncIterator


class ThinkParser:
    """Stream-parser for <think>...</think> tags in model output."""

    def __init__(self):
        self.buffer = ""
        self.in_thinking = False

    def feed(self, text: str):
        """Yield {type, data} events."""
        self.buffer += text
        while self.buffer:
            if not self.in_thinking:
                idx = self.buffer.find("<think>")
                if idx == -1:
                    if self.buffer:
                        chunk = self.buffer
                        self.buffer = ""
                        yield {"type": "content", "data": chunk}
                    break
                else:
                    if idx > 0:
                        yield {"type": "content", "data": self.buffer[:idx]}
                    self.buffer = self.buffer[idx + 7 :]
                    self.in_thinking = True
            else:
                idx = self.buffer.find("</think>")
                if idx == -1:
                    if self.buffer:
                        chunk = self.buffer
                        self.buffer = ""
                        yield {"type": "reasoning", "data": chunk}
                    break
                else:
                    if idx > 0:
                        yield {"type": "reasoning", "data": self.buffer[:idx]}
                    self.buffer = self.buffer[idx + 8 :]
                    self.in_thinking = False


class LLMClient:
    def __init__(
        self,
        base_url: str = "http://localhost:11434/v1",
        api_key: str = "",
        model: str = "llama3",
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    async def chat_stream(
        self, messages: list, temperature: float = 0.7
    ) -> AsyncIterator[dict]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/chat/completions", headers=headers, json=payload
                ) as resp:
                    if resp.status != 200:
                        error_text = await resp.text()
                        yield {"type": "error", "data": f"[Error: {resp.status}] {error_text}"}
                        return

                    parser = ThinkParser()
                    async for line in resp.content:
                        line = line.decode("utf-8").strip()
                        if not line or not line.startswith("data: "):
                            continue
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            delta = chunk.get("choices", [{}])[0].get("delta", {})

                            # Native reasoning_content (DeepSeek etc.)
                            reasoning = delta.get("reasoning_content", "")
                            if reasoning:
                                yield {"type": "reasoning", "data": reasoning}

                            content = delta.get("content", "")
                            if content:
                                for event in parser.feed(content):
                                    yield event
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            yield {"type": "error", "data": f"\n[Connection Error: {e}]"}

    async def chat_with_tools(
        self, messages: list, tools: list, temperature: float = 0.7
    ) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "tools": tools,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                ) as resp:
                    if resp.status != 200:
                        error_text = await resp.text()
                        return {"error": f"[Error: {resp.status}] {error_text}"}

                    data = await resp.json()
                    choice = data.get("choices", [{}])[0]
                    message = choice.get("message", {})
                    return {
                        "content": message.get("content", ""),
                        "tool_calls": message.get("tool_calls", []),
                        "finish_reason": choice.get("finish_reason", ""),
                    }
        except Exception as e:
            return {"error": f"[Connection Error: {e}]"}

    async def mock_stream(self, prompt: str) -> AsyncIterator[dict]:
        thinking = [
            "让我思考一下...",
            "\n用户发了一个测试消息，",
            "\n我需要展示思考过程和正式回复的分隔效果。",
        ]
        content = [
            "\n\n这是正式回复。",
            "\n思考过程已经折叠展示在上方。",
            "\n你可以看到 UI 成功把 reasoning 和 content 分开了。",
            "\n\n```python\n",
            "print('Hello, Agent!')\n",
            "```\n\n",
            "实际接入 LLM 时，",
            "支持 DeepSeek 的 reasoning_content 和 QwQ 的 <think> 标签。",
        ]
        for word in thinking:
            yield {"type": "reasoning", "data": word}
            await asyncio.sleep(0.1)
        for word in content:
            yield {"type": "content", "data": word}
            await asyncio.sleep(0.08)
