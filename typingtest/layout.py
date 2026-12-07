"""把目标词排成可折行的字形，并标出光标。"""

from __future__ import annotations

from dataclasses import dataclass

from typingtest.text import char_width


@dataclass(frozen=True)
class Glyph:
    ch: str
    style: str
    caret: bool = False


def build_glyphs(texts: list[str], typed: list[str], index: int) -> list[Glyph]:
    glyphs: list[Glyph] = []
    caret_on_next_space = False
    for i, text in enumerate(texts):
        if i > 0:
            glyphs.append(Glyph(" ", "space", caret=caret_on_next_space))
            caret_on_next_space = False
        buf = typed[i] if i < len(typed) else ""
        if i < index:
            glyphs.extend(_submitted(text, buf))
            continue
        if i > index:
            glyphs.extend(Glyph(ch, "dim") for ch in text)
            continue
        for n, ch in enumerate(buf):
            if n < len(text) and ch == text[n]:
                glyphs.append(Glyph(ch, "ok"))
            elif n < len(text):
                glyphs.append(Glyph(ch, "bad"))
            else:
                glyphs.append(Glyph(ch, "extra"))
        if len(buf) < len(text):
            for n, ch in enumerate(text[len(buf) :]):
                glyphs.append(Glyph(ch, "pending", caret=(n == 0)))
        else:
            caret_on_next_space = True
    if caret_on_next_space:
        glyphs.append(Glyph(" ", "space", caret=True))
    return glyphs


def _submitted(text: str, buf: str) -> list[Glyph]:
    glyphs: list[Glyph] = []
    for n, ch in enumerate(buf):
        if n < len(text) and ch == text[n]:
            glyphs.append(Glyph(ch, "ok"))
        elif n < len(text):
            glyphs.append(Glyph(ch, "bad"))
        else:
            glyphs.append(Glyph(ch, "extra"))
    for ch in text[len(buf) :]:
        glyphs.append(Glyph(ch, "bad"))
    return glyphs


def wrap_glyphs(glyphs: list[Glyph], width: int) -> list[list[Glyph]]:
    """按词折行。一个词放不下当前行时，整词移到下一行。"""
    width = max(4, width)
    lines: list[list[Glyph]] = [[]]
    col = 0
    for gi, glyph in enumerate(glyphs):
        w = char_width(glyph.ch)
        if w <= 0:
            w = 1
        if glyph.ch == " " and not glyph.caret:
            word_w = 0
            for nxt in glyphs[gi + 1 :]:
                if nxt.ch == " ":
                    break
                nw = char_width(nxt.ch)
                word_w += nw if nw > 0 else 1
            if col > 0 and col + 1 + word_w > width:
                lines.append([])
                col = 0
                continue
            if col == 0:
                continue
        if col + w > width and col > 0:
            lines.append([])
            col = 0
            if glyph.ch == " " and not glyph.caret:
                continue
        lines[-1].append(glyph)
        col += w
    while lines and not lines[-1]:
        lines.pop()
    return lines or [[]]


def focus_lines(
    lines: list[list[Glyph]],
    before: int = 1,
    total: int = 3,
) -> list[list[Glyph]]:
    focus = 0
    for i, line in enumerate(lines):
        if any(glyph.caret for glyph in line):
            focus = i
            break
    start = max(0, focus - before)
    return lines[start : start + total]


def column_chart(values: list[float], height: int) -> list[str]:
    """竖向柱状图。方块字符列宽不是 1 时退回 ASCII。"""
    if height <= 0:
        return []
    full, half, low, empty = _bars()
    if not values:
        return [""] * height
    peak = max(values) if values else 0.0
    rows = [[empty] * len(values) for _ in range(height)]
    if peak <= 0:
        return ["".join(row) for row in rows]
    for x, value in enumerate(values):
        filled = max(0.0, value) / peak * height
        for row in range(height):
            cell = filled - (height - 1 - row)
            if cell >= 0.85:
                rows[row][x] = full
            elif cell >= 0.4:
                rows[row][x] = half
            elif cell > 0.05:
                rows[row][x] = low
    return ["".join(row) for row in rows]


def _bars() -> tuple[str, str, str, str]:
    if char_width("█") == 1 and char_width("▄") == 1 and char_width("▂") == 1:
        return "█", "▄", "▂", " "
    return "#", "+", ".", " "
