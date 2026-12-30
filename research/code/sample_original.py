"""Render the two anonymous manuscripts with their original clause identifiers."""

from core import segments


def numbered(text):
    parts = segments(text)
    marked = text
    for j, x in reversed(list(parts.items())):
        at = x["start"]
        marked = marked[:at] + f"〔{j}〕" + marked[at:]
    return marked
