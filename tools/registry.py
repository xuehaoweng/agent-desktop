import inspect
import json
from typing import Callable, Dict
from dataclasses import dataclass


@dataclass
class ToolDefinition:
    name: str
    description: str
    parameters: dict
    func: Callable


class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, ToolDefinition] = {}

    def register(self, name: str, description: str, parameters: dict):
        def decorator(func: Callable):
            self._tools[name] = ToolDefinition(
                name=name,
                description=description,
                parameters=parameters,
                func=func,
            )
            return func

        return decorator

    def get_definitions(self) -> list:
        return [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters,
                },
            }
            for t in self._tools.values()
        ]

    def execute(self, name: str, arguments: dict) -> str:
        if name not in self._tools:
            return f"[Error: Tool '{name}' not found]"
        tool = self._tools[name]
        try:
            sig = inspect.signature(tool.func)
            if len(sig.parameters) == 0:
                result = tool.func()
            else:
                result = tool.func(**arguments)
            if not isinstance(result, str):
                result = json.dumps(result, ensure_ascii=False)
            return result
        except Exception as e:
            return f"[Error executing {name}: {e}]"


registry = ToolRegistry()
