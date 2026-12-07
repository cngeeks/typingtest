"""字符显示宽度。必须和 curses 使用的 libc wcwidth 一致。"""

from __future__ import annotations

import ctypes
import unicodedata

_LIBC = ctypes.CDLL(None)
_LIBC.wcwidth.argtypes = [ctypes.c_wchar]
_LIBC.wcwidth.restype = ctypes.c_int


def char_width(ch: str) -> int:
    """返回单个字符的列宽。组合字符为 0，汉字通常为 2。"""
    if len(ch) != 1:
        return sum(char_width(part) for part in ch)
    width = -1
    try:
        width = int(_LIBC.wcwidth(ch))
    except (ctypes.ArgumentError, ValueError):
        width = -1
    if width > 0:
        return width
    if width == 0:
        return 0
    if unicodedata.category(ch).startswith("C"):
        return 0
    if unicodedata.east_asian_width(ch) in ("F", "W"):
        return 2
    return 1


def text_width(text: str) -> int:
    return sum(char_width(ch) for ch in text)
