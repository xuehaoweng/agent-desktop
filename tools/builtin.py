import json
import pyperclip
from datetime import datetime
from .registry import registry


@registry.register(
    name="get_current_time",
    description="Get the current date and time.",
    parameters={"type": "object", "properties": {}, "required": []},
)
def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@registry.register(
    name="calculator",
    description="Evaluate a simple mathematical expression. Supports +, -, *, /, **, parentheses.",
    parameters={
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "Math expression like '2 + 3 * 4'",
            }
        },
        "required": ["expression"],
    },
)
def calculator(expression: str):
    try:
        allowed = set("0123456789+-*/(). **")
        if not all(c in allowed for c in expression):
            return "Error: Invalid characters in expression"
        result = eval(expression, {"__builtins__": {}}, {})
        return str(result)
    except Exception as e:
        return f"Error: {e}"


@registry.register(
    name="read_clipboard",
    description="Read the current content from the system clipboard.",
    parameters={"type": "object", "properties": {}, "required": []},
)
def read_clipboard():
    try:
        return pyperclip.paste() or "(clipboard is empty)"
    except Exception as e:
        return f"Error reading clipboard: {e}"


@registry.register(
    name="write_clipboard",
    description="Write text to the system clipboard.",
    parameters={
        "type": "object",
        "properties": {"text": {"type": "string", "description": "Text to copy"}},
        "required": ["text"],
    },
)
def write_clipboard(text: str):
    try:
        pyperclip.copy(text)
        return "Clipboard updated successfully."
    except Exception as e:
        return f"Error writing clipboard: {e}"
