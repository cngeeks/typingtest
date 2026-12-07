"""curses 界面。"""

from __future__ import annotations

import argparse
import curses
import locale
import os
import random
import sys
import time
import unicodedata

from typingtest.engine import Config, TypingTest
from typingtest.layout import build_glyphs, column_chart, focus_lines, wrap_glyphs
from typingtest.stats import Stats, downsample
from typingtest.text import char_width, text_width

TIME_CHOICES = (15, 30, 60, 120)
WORD_CHOICES = (10, 25, 50, 100)
LABELS = ("WPM", "CPM", "Accuracy", "Error Rate", "Consistency", "Time")
_CONTROLS = {
    "esc",
    "enter",
    "tab",
    "backspace",
    "up",
    "down",
    "left",
    "right",
    "resize",
}


def setup_locale() -> None:
    for name in ("", "C.UTF-8", "zh_CN.UTF-8"):
        try:
            locale.setlocale(locale.LC_ALL, name)
            return
        except locale.Error:
            continue


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="typingtest",
        description="终端打字测试，支持 English 和中文",
    )
    parser.add_argument("--language", choices=("en", "zh"), default="en", help="en 或 zh")
    parser.add_argument("--mode", choices=("time", "words"), default="time", help="计时或词数")
    parser.add_argument("--time", type=int, choices=TIME_CHOICES, default=30, help="计时秒数")
    parser.add_argument("--words", type=int, choices=WORD_CHOICES, default=25, help="词数")
    parser.add_argument("--pinyin", action="store_true", help="中文测试显示拼音")
    parser.add_argument("--seed", type=int, default=None, help="固定抽词顺序")
    parser.add_argument("--start", action="store_true", help="跳过菜单直接开始")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not sys.stdout.isatty():
        sys.stderr.write("请在交互式终端中运行 typingtest。\n")
        return 1
    setup_locale()
    os.environ.setdefault("ESCDELAY", "25")
    try:
        curses.wrapper(lambda screen: App(screen, args).run())
    except KeyboardInterrupt:
        return 0
    except curses.error as exc:
        sys.stderr.write(f"终端初始化失败: {exc}\n")
        return 1
    return 0


def fmt_int(value: float) -> str:
    return str(int(round(value)))


def fmt_pct(value: float) -> str:
    return f"{value:.1f}%"


def fmt_time(value: float) -> str:
    return f"{value:.1f}s"


def fmt_cons(value: float | None) -> str:
    if value is None:
        return "--"
    return f"{int(round(value))}%"


def clip_width(text: str, width: int) -> str:
    if width <= 0:
        return ""
    out: list[str] = []
    used = 0
    for ch in text:
        w = char_width(ch)
        if w <= 0:
            continue
        if used + w > width:
            break
        out.append(ch)
        used += w
    return "".join(out)


class Theme:
    def __init__(self) -> None:
        self.ok = curses.A_BOLD
        self.dim = curses.A_DIM
        self.bad = curses.A_BOLD
        self.accent = curses.A_BOLD
        self.muted = curses.A_DIM
        self.good = curses.A_BOLD
        self.text = 0
        self.caret = curses.A_REVERSE
        self.title = curses.A_BOLD
        try:
            curses.start_color()
        except curses.error:
            return
        try:
            curses.use_default_colors()
            background = -1
        except curses.error:
            background = curses.COLOR_BLACK
        if curses.COLORS >= 256:
            mapping = {1: 230, 2: 241, 3: 203, 4: 221, 5: 245, 6: 114, 7: 252}
            for index, fg in mapping.items():
                curses.init_pair(index, fg, background)
            curses.init_pair(8, 16, 221)
        else:
            curses.init_pair(1, curses.COLOR_WHITE, background)
            curses.init_pair(2, curses.COLOR_WHITE, background)
            curses.init_pair(3, curses.COLOR_RED, background)
            curses.init_pair(4, curses.COLOR_YELLOW, background)
            curses.init_pair(5, curses.COLOR_WHITE, background)
            curses.init_pair(6, curses.COLOR_GREEN, background)
            curses.init_pair(7, curses.COLOR_WHITE, background)
            curses.init_pair(8, curses.COLOR_BLACK, curses.COLOR_YELLOW)
        self.ok = curses.color_pair(1)
        self.dim = curses.color_pair(2) | (0 if curses.COLORS >= 256 else curses.A_DIM)
        self.bad = curses.color_pair(3) | curses.A_BOLD
        self.accent = curses.color_pair(4)
        self.muted = curses.color_pair(5) | (0 if curses.COLORS >= 256 else curses.A_DIM)
        self.good = curses.color_pair(6)
        self.text = curses.color_pair(7)
        self.caret = curses.color_pair(8)
        self.title = curses.color_pair(4) | curses.A_BOLD

    def glyph(self, style: str) -> int:
        return {
            "ok": self.ok,
            "bad": self.bad,
            "extra": self.bad,
            "pending": self.text,
            "dim": self.dim,
            "space": self.dim,
        }.get(style, self.text)


class Input:
    def __init__(self, screen: curses.window) -> None:
        self.screen = screen
        self.screen.keypad(True)
        self.screen.timeout(50)

    def read_batch(self) -> tuple[list[str], bool]:
        first = self._read_one(50)
        if first is None:
            return [], False
        keys = [first]
        while len(keys) < 64:
            nxt = self._read_one(0)
            if nxt is None:
                break
            keys.append(nxt)
        self.screen.timeout(50)
        typed = [key for key in keys if key not in _CONTROLS]
        if len(typed) >= 8:
            return [key for key in keys if key in _CONTROLS], True
        return keys, False

    def _read_one(self, wait_ms: int) -> str | None:
        ch = self._get(wait_ms)
        if ch is None:
            return None
        if ch == curses.KEY_RESIZE:
            return "resize"
        if isinstance(ch, int):
            return {
                curses.KEY_BACKSPACE: "backspace",
                curses.KEY_DC: "backspace",
                curses.KEY_ENTER: "enter",
                curses.KEY_UP: "up",
                curses.KEY_DOWN: "down",
                curses.KEY_LEFT: "left",
                curses.KEY_RIGHT: "right",
            }.get(ch)
        if ch in ("\x7f", "\b", "\x08"):
            return "backspace"
        if ch in ("\r", "\n"):
            return "enter"
        if ch == "\t":
            return "tab"
        if ch == "\x03":
            raise KeyboardInterrupt
        if ch == "\x1b":
            return self._escape()
        if unicodedata.category(ch).startswith("C"):
            return None
        return ch

    def _escape(self) -> str | None:
        got = ""
        target = "[200~"
        while len(got) < len(target):
            ch = self._get(0)
            if not isinstance(ch, str):
                break
            got += ch
            if not target.startswith(got):
                break
        if got.startswith("[200~"):
            self._drain_paste()
            return None
        if got == "":
            return "esc"
        return None

    def _drain_paste(self) -> None:
        buf = ""
        idle = 0
        while idle < 3 and len(buf) < 20000:
            ch = self._get(10)
            if ch is None:
                idle += 1
                continue
            idle = 0
            if isinstance(ch, str):
                buf += ch
                if "[201~" in buf:
                    return

    def _get(self, wait_ms: int):
        self.screen.timeout(wait_ms)
        try:
            return self.screen.get_wch()
        except curses.error:
            return None


class App:
    def __init__(self, screen: curses.window, args: argparse.Namespace) -> None:
        self.screen = screen
        self.seed = args.seed
        self.seed_used = False
        self.autostart = args.start
        self.lang_i = 0 if args.language == "en" else 1
        self.mode_i = 0 if args.mode == "time" else 1
        self.time_i = TIME_CHOICES.index(args.time)
        self.word_i = WORD_CHOICES.index(args.words)
        self.pinyin_i = 1 if args.pinyin else 0
        self.row = 0
        self.state = "home"
        self.test: TypingTest | None = None
        self.notice = ""
        self.notice_until = 0.0
        self.rows = 0
        self.cols = 0
        self.theme = Theme()

    def run(self) -> None:
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        self.keys = Input(self.screen)
        if self.autostart:
            self.start_test()
        while True:
            now = time.perf_counter()
            self._advance_clock(now)
            self.draw(now)
            batch, pasted = self.keys.read_batch()
            if pasted:
                self.notice = "已忽略粘贴"
                self.notice_until = time.perf_counter() + 1.2
            for key in batch:
                previous = self.state
                if self.on_key(key, time.perf_counter()) == "quit":
                    return
                if self.state != previous:
                    break

    def _advance_clock(self, now: float) -> None:
        if self.state != "test" or self.test is None or self.test.finished:
            return
        self.test.tick(now)
        if self.test.finished:
            self.state = "result"

    def on_key(self, key: str, now: float) -> str | None:
        if key == "resize":
            return None
        if self.state == "home":
            return self.on_home(key)
        if self.state == "test":
            return self.on_test(key, now)
        return self.on_result(key)

    def on_home(self, key: str) -> str | None:
        if key == "q":
            return "quit"
        if key in ("enter", " "):
            self.start_test()
            return None
        if key == "up":
            self.move_row(-1)
        elif key == "down":
            self.move_row(1)
        elif key == "left":
            self.nudge(-1)
        elif key == "right":
            self.nudge(1)
        elif key == "e":
            self.lang_i = 0
            self.row = 0
        elif key == "z":
            self.lang_i = 1
            self.row = 0
        elif key == "t":
            self.mode_i = 0
            self.row = 1
        elif key == "w":
            self.mode_i = 1
            self.row = 1
        elif key in "1234":
            self.row = 2
            index = int(key) - 1
            if self.mode_i == 0:
                self.time_i = index
            else:
                self.word_i = index
        elif key == "p" and self.lang_i == 1:
            self.pinyin_i = 1 - self.pinyin_i
            self.row = 3
        if self.row not in self.menu_rows():
            self.row = self.menu_rows()[-1]
        return None

    def on_test(self, key: str, now: float) -> str | None:
        test = self.test
        if test is None:
            self.state = "home"
            return None
        if key == "esc":
            if test.phase() == "ready":
                self.state = "home"
            else:
                test.finish(now)
                self.state = "result"
            return None
        if key == "tab":
            self.test = self.make_test()
            return None
        if key == "enter":
            key = " "
        if key in ("up", "down", "left", "right"):
            return None
        test.handle(key, now)
        if test.finished:
            self.state = "result"
        return None

    def on_result(self, key: str) -> str | None:
        if key == "q":
            return "quit"
        if key == "esc":
            self.state = "home"
            return None
        if key in ("enter", "tab", "r"):
            self.test = self.make_test()
            self.state = "test"
        return None

    def menu_rows(self) -> list[int]:
        if self.lang_i == 1:
            return [0, 1, 2, 3]
        return [0, 1, 2]

    def move_row(self, delta: int) -> None:
        rows = self.menu_rows()
        if self.row not in rows:
            self.row = rows[0]
        index = rows.index(self.row)
        self.row = rows[(index + delta) % len(rows)]

    def nudge(self, delta: int) -> None:
        if self.row == 0:
            self.lang_i = (self.lang_i + delta) % 2
        elif self.row == 1:
            self.mode_i = (self.mode_i + delta) % 2
        elif self.row == 2:
            if self.mode_i == 0:
                self.time_i = (self.time_i + delta) % len(TIME_CHOICES)
            else:
                self.word_i = (self.word_i + delta) % len(WORD_CHOICES)
        elif self.row == 3 and self.lang_i == 1:
            self.pinyin_i = (self.pinyin_i + delta) % 2
        if self.row not in self.menu_rows():
            self.row = 2

    def current_config(self) -> Config:
        return Config(
            language="en" if self.lang_i == 0 else "zh",
            mode="time" if self.mode_i == 0 else "words",
            duration=TIME_CHOICES[self.time_i],
            word_count=WORD_CHOICES[self.word_i],
            pinyin=bool(self.pinyin_i) and self.lang_i == 1,
        )

    def make_test(self) -> TypingTest:
        if self.seed is not None and not self.seed_used:
            rng = random.Random(self.seed)
            self.seed_used = True
        else:
            rng = random.Random()
        return TypingTest(self.current_config(), rng)

    def start_test(self) -> None:
        self.test = self.make_test()
        self.state = "test"

    def draw(self, now: float) -> None:
        self.rows, self.cols = self.screen.getmaxyx()
        self.screen.erase()
        if self.rows < 16 or self.cols < 48:
            message = "请把窗口拉大到至少 48x16"
            y = max(0, self.rows // 2)
            x = max(0, (self.cols - text_width(message)) // 2)
            self.add_text(y, x, message, self.theme.text)
            self.screen.refresh()
            return
        if self.state == "home":
            self.draw_home()
        elif self.state == "test" and self.test is not None:
            self.draw_test(now)
        elif self.state == "result" and self.test is not None:
            self.draw_result(now)
        self.screen.refresh()

    def draw_home(self) -> None:
        left, width = self.content_box()
        menu_n = 4 if self.lang_i == 1 else 3
        y = max(1, (self.rows - (9 + menu_n)) // 2)
        self.draw_center(y, "typingtest", self.theme.title, left, width)
        y += 1
        self.draw_center(y, "终端打字测试", self.theme.muted, left, width)
        y += 2
        rows: list[tuple[int, str, list[tuple[str, bool]]]] = [
            (0, "语言", [("English", self.lang_i == 0), ("中文", self.lang_i == 1)]),
            (1, "方式", [("计时", self.mode_i == 0), ("词数", self.mode_i == 1)]),
        ]
        if self.mode_i == 0:
            amount = [(f"{n}s", i == self.time_i) for i, n in enumerate(TIME_CHOICES)]
        else:
            amount = [(f"{n} 词", i == self.word_i) for i, n in enumerate(WORD_CHOICES)]
        rows.append((2, "数量", amount))
        if self.lang_i == 1:
            rows.append((3, "拼音", [("关", self.pinyin_i == 0), ("开", self.pinyin_i == 1)]))
        for row_id, title, options in rows:
            self.draw_menu_row(y, left, row_id, title, options)
            y += 1
        y += 1
        self.draw_center(y, "e 英文    z 中文    t 计时    w 词数", self.theme.muted, left, width)
        y += 1
        self.draw_center(y, "1-4 篇幅    p 拼音    enter 开始    q 退出", self.theme.muted, left, width)
        y += 2
        self.draw_center(y, "英文按空格确认. 中文写完自动换词.", self.theme.dim, left, width)
        y += 1
        self.draw_center(y, "中文需用系统输入法.", self.theme.dim, left, width)

    def draw_menu_row(
        self,
        y: int,
        left: int,
        row_id: int,
        title: str,
        options: list[tuple[str, bool]],
    ) -> None:
        focused = self.row == row_id
        x = left
        marker = "> " if focused else "  "
        x = self.add_text(y, x, marker, self.theme.accent if focused else self.theme.dim)
        pad = max(0, 6 - text_width(title))
        x = self.add_text(
            y,
            x,
            title + (" " * pad),
            self.theme.accent if focused else self.theme.muted,
        )
        for index, (text, selected) in enumerate(options):
            x = self.add_text(y, x, "  " if index else " ", self.theme.text)
            chip = f" {text} "
            attr = self.theme.caret if selected else self.theme.text
            x = self.add_text(y, x, chip, attr)

    def draw_test(self, now: float) -> None:
        test = self.test
        assert test is not None
        stats = test.stats(now)
        left, width = self.content_box()
        self.draw_header(left, width, test.config.label())
        items = self.metric_items(stats, test.started_at is not None, test.finished)
        grid_bottom = self.draw_metric_grid(items, 1, left, width)
        footer_y = self.rows - 2
        show_pinyin = bool(test.config.pinyin and test.config.language == "zh")
        band_top = grid_bottom
        band_h = max(0, footer_y - 1 - band_top + 1)
        pinyin_h = 2 if show_pinyin else 0
        word_lines = 3 if band_h >= pinyin_h + 3 else max(0, band_h - pinyin_h)
        block = pinyin_h + word_lines
        start = band_top + (1 if band_h > block else 0)
        if start + block >= footer_y:
            start = max(band_top, footer_y - block)
        if show_pinyin:
            hint = test.current_hint()
            if hint:
                self.draw_center(start, hint, self.theme.accent, left, width)
            start += 2
        if word_lines > 0:
            self.draw_words(test, start, left, width, word_lines, int(now * 2) % 2 == 0)
        self.draw_footer(footer_y, left, width, *self.footer_parts(test, now))

    def footer_parts(self, test: TypingTest, now: float) -> tuple[str, str]:
        if self.notice and now < self.notice_until:
            right = self.notice
        elif test.phase() == "ready":
            right = ""
        elif test.config.mode == "time":
            right = f"剩余 {test.remaining(now) or 0:.1f}s"
        else:
            right = f"{test.submitted}/{test.config.word_count}"
        if test.phase() == "ready" and test.config.language == "zh":
            left = "输入汉字开始    tab 换一组    esc 返回"
        elif test.phase() == "ready":
            left = "开始打字    tab 换一组    esc 返回"
        else:
            left = "tab 重来    esc 结算    ctrl-c 退出"
        return left, right

    def draw_result(self, now: float) -> None:
        test = self.test
        assert test is not None
        stats = test.stats(now)
        left, width = self.content_box()
        self.draw_header(left, width, test.config.label())
        y = 2
        self.draw_center(y, "完成", self.theme.title, left, width)
        y += 1
        detail = (
            f"正确字符 {stats.correct_chars}"
            f"  ·  错误按键 {stats.incorrect_keystrokes}"
            f"  ·  完成 {stats.submitted_words} 词"
        )
        self.draw_center(y, detail, self.theme.muted, left, width)
        y += 2
        items = self.metric_items(stats, True, True)
        y = self.draw_metric_grid(items, y, left, width)
        footer_y = self.rows - 2
        if stats.series and footer_y - y >= 6:
            series = downsample(list(stats.series), max(8, width))
            for line in column_chart(series, 3):
                self.draw_center(y, line, self.theme.accent, left, width)
                y += 1
            self.draw_center(y, "每秒 WPM", self.theme.muted, left, width)
            y += 2
        if footer_y - y >= 2:
            self.draw_center(y, "错误按键在退格之后仍然计入", self.theme.dim, left, width)
            y += 1
            self.draw_center(y, "Consistency 看每个词的速度是否接近", self.theme.dim, left, width)
        self.draw_footer(footer_y, left, width, "enter 再来    esc 菜单    q 退出")

    def draw_header(self, left: int, width: int, label: str) -> None:
        self.add_text(0, left, "typingtest", self.theme.muted)
        label_w = text_width(label)
        if text_width("typingtest") + 2 + label_w <= width:
            self.add_text(0, left + width - label_w, label, self.theme.accent)

    def draw_footer(self, y: int, left: int, width: int, left_text: str, right_text: str = "") -> None:
        right_w = text_width(right_text) if right_text else 0
        room = width - (right_w + 2 if right_text else 0)
        self.add_text(y, left, clip_width(left_text, max(0, room)), self.theme.muted)
        if right_text and right_w <= width:
            self.add_text(y, left + width - right_w, right_text, self.theme.accent)

    def draw_metric_grid(
        self,
        items: list[tuple[str, str, int]],
        top: int,
        left: int,
        width: int,
    ) -> int:
        col_w = max(8, width // 3)
        y = top
        for row in range(2):
            for index, (value, label, attr) in enumerate(items[row * 3 : (row + 1) * 3]):
                cell = left + index * col_w
                value = clip_width(value, col_w)
                label = clip_width(label, col_w)
                vx = cell + max(0, (col_w - text_width(value)) // 2)
                lx = cell + max(0, (col_w - text_width(label)) // 2)
                self.add_text(y, vx, value, attr)
                self.add_text(y + 1, lx, label, self.theme.muted)
            y += 3
        return y

    def metric_items(
        self,
        stats: Stats,
        started: bool,
        finished: bool,
    ) -> list[tuple[str, str, int]]:
        if not started and not finished:
            return [("--", label, self.theme.muted) for label in LABELS]
        show_speed = finished or stats.elapsed >= 0.35
        values = [
            fmt_int(stats.wpm) if show_speed else "--",
            fmt_int(stats.cpm) if show_speed else "--",
            fmt_pct(stats.accuracy),
            fmt_pct(stats.error_rate),
            fmt_cons(stats.consistency) if show_speed else "--",
            fmt_time(stats.elapsed),
        ]
        items: list[tuple[str, str, int]] = []
        for label, value in zip(LABELS, values):
            if value == "--":
                attr = self.theme.muted
            else:
                attr = self.value_attr(label, stats)
            items.append((value, label, attr))
        return items

    def value_attr(self, label: str, stats: Stats) -> int:
        if label == "WPM":
            return self.theme.accent | curses.A_BOLD
        if label in ("CPM", "Time"):
            return self.theme.text
        if label == "Accuracy":
            return self.score_attr(stats.accuracy, 98, 90)
        if label == "Error Rate":
            return self.score_attr(100.0 - stats.error_rate, 98, 92)
        if label == "Consistency" and stats.consistency is not None:
            return self.score_attr(stats.consistency, 85, 70)
        return self.theme.text

    def score_attr(self, value: float, good: float, mid: float) -> int:
        if value >= good:
            return self.theme.good
        if value >= mid:
            return self.theme.accent
        return self.theme.bad

    def draw_words(
        self,
        test: TypingTest,
        top: int,
        left: int,
        width: int,
        lines_n: int,
        blink: bool,
    ) -> None:
        start = max(0, test.index - 30)
        end = min(len(test.words), max(start + 1, test.index + 80))
        texts = [word.text for word in test.words[start:end]]
        typed = test.typed[start:end]
        glyphs = build_glyphs(texts, typed, test.index - start)
        view = focus_lines(wrap_glyphs(glyphs, width), 1, lines_n)
        for row, line in enumerate(view):
            x = left
            for glyph in line:
                w = char_width(glyph.ch)
                if w <= 0:
                    continue
                if x + w > left + width:
                    break
                attr = self.theme.caret if glyph.caret and blink else self.theme.glyph(glyph.style)
                self.add_text(top + row, x, glyph.ch, attr)
                x += w

    def draw_center(self, y: int, text: str, attr: int, left: int, width: int) -> None:
        text = clip_width(text, width)
        x = left + max(0, (width - text_width(text)) // 2)
        self.add_text(y, x, text, attr)

    def content_box(self) -> tuple[int, int]:
        width = min(76, max(20, self.cols - 4))
        left = max(0, (self.cols - width) // 2)
        return left, width

    def add_text(self, y: int, x: int, text: str, attr: int) -> int:
        if y < 0 or y >= self.rows or x >= self.cols:
            return x
        i = 0
        while i < len(text):
            ch = text[i]
            if char_width(ch) == 1 and ord(ch) < 128:
                j = i + 1
                while j < len(text) and char_width(text[j]) == 1 and ord(text[j]) < 128:
                    j += 1
                chunk = text[i:j]
                if not self._write(y, x, chunk, attr):
                    return x
                x += len(chunk)
                i = j
                continue
            w = char_width(ch)
            if w <= 0:
                i += 1
                continue
            if not self._write(y, x, ch, attr):
                return x
            x += w
            i += 1
        return x

    def _write(self, y: int, x: int, text: str, attr: int) -> bool:
        width = text_width(text)
        if x < 0 or y < 0 or y >= self.rows or x + width > self.cols:
            return False
        if y == self.rows - 1 and x + width >= self.cols:
            return False
        try:
            self.screen.addstr(y, x, text, attr)
        except curses.error:
            return False
        return True
