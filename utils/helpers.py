import re


def estimate_lines(text: str, wrap_width: int = 80) -> int:
    lines = 0
    for raw_line in text.split("\n"):
        lines += max(1, (len(raw_line) // wrap_width) + 1)
    return lines


def truncate_title(text: str, max_len: int = 20) -> str:
    text = text.replace("\n", " ").strip()
    if len(text) > max_len:
        return text[: max_len - 1] + "…"
    return text
