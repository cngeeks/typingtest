"""词库、成绩和排版。"""

from __future__ import annotations

import locale
import random
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from typingtest.engine import Config, TypingTest, matching
from typingtest.layout import build_glyphs, column_chart, wrap_glyphs
from typingtest.stats import consistency_of, downsample
from typingtest.text import char_width
from typingtest.words import EN_WORDS, ZH_WORDS, Word, generate_words


def setUpModule() -> None:
    for name in ("C.UTF-8", "zh_CN.UTF-8", ""):
        try:
            locale.setlocale(locale.LC_ALL, name)
            return
        except locale.Error:
            continue


def script(words: list[str], language: str = "en", mode: str = "words") -> TypingTest:
    return TypingTest(
        Config(language, mode, 30, len(words), False),
        random.Random(0),
        words=[Word(word, "") for word in words],
    )


class WordListTests(unittest.TestCase):
    def test_english_pool(self) -> None:
        seen: set[str] = set()
        self.assertGreaterEqual(len(EN_WORDS), 200)
        for word in EN_WORDS:
            self.assertGreaterEqual(len(word.text), 2)
            self.assertTrue(word.text.isalpha())
            self.assertEqual(word.text, word.text.lower())
            self.assertNotIn(word.text, seen)
            self.assertEqual(word.hint, "")
            seen.add(word.text)

    def test_chinese_pool(self) -> None:
        seen: set[str] = set()
        syllable = re.compile(r"[a-zü]+[1-5]\Z")
        self.assertGreaterEqual(len(ZH_WORDS), 150)
        for word in ZH_WORDS:
            self.assertGreaterEqual(len(word.text), 2)
            self.assertNotIn(word.text, seen)
            seen.add(word.text)
            for ch in word.text:
                self.assertTrue(0x4E00 <= ord(ch) <= 0x9FFF)
            parts = word.hint.split()
            self.assertEqual(len(parts), len(word.text))
            for part in parts:
                self.assertIsNotNone(syllable.fullmatch(part))

    def test_generate_avoids_recent_repeat(self) -> None:
        words = generate_words("en", 30, random.Random(3))
        self.assertEqual(len(words), 30)
        self.assertTrue(all(a.text != b.text for a, b in zip(words, words[1:])))


class StatsTests(unittest.TestCase):
    def test_consistency_edges(self) -> None:
        self.assertIsNone(consistency_of([]))
        self.assertIsNone(consistency_of([40]))
        self.assertIsNone(consistency_of([0, 0]))
        self.assertEqual(consistency_of([36, 36, 36]), 100)
        self.assertEqual(consistency_of([36, 24]), 80)

    def test_downsample_averages_pairs(self) -> None:
        self.assertEqual(downsample([1, 3, 10, 30], 2), [2, 20])

    def test_matching_is_positional(self) -> None:
        self.assertEqual(matching("hello", "hallo"), 4)
        self.assertEqual(matching("ab", "a"), 1)
        self.assertEqual(matching("ab", "abx"), 2)


class EngineTests(unittest.TestCase):
    def test_perfect_english_words(self) -> None:
        test = script(["ab", "cd"])
        test.handle("a", 10.0)
        test.handle("b", 10.5)
        test.handle(" ", 11.0)
        test.handle("c", 11.5)
        test.handle("d", 12.0)
        stats = test.stats(99)
        self.assertTrue(test.finished)
        self.assertEqual(stats.elapsed, 2)
        self.assertEqual(stats.correct_chars, 5)
        self.assertEqual(stats.wpm, 30)
        self.assertEqual(stats.cpm, 150)
        self.assertEqual(stats.accuracy, 100)
        self.assertEqual(stats.error_rate, 0)
        self.assertEqual(stats.consistency, 80)
        self.assertEqual(stats.submitted_words, 2)
        self.assertEqual(stats.series, (24.0, 36.0))
        self.assertEqual(sum(delta for _, delta in test.events), stats.correct_chars)

    def test_corrected_mistake_still_counts(self) -> None:
        test = script(["ab", "cd"])
        test.handle("a", 1)
        test.handle("x", 2)
        test.handle("backspace", 3)
        test.handle("b", 4)
        test.handle(" ", 5)
        stats = test.stats(5)
        self.assertEqual(test.typed[0], "ab")
        self.assertEqual(test.index, 1)
        self.assertEqual(stats.accuracy, 75)
        self.assertEqual(stats.error_rate, 25)
        self.assertEqual(stats.correct_chars, 3)
        self.assertEqual(sum(delta for _, delta in test.events), 3)

    def test_space_does_not_start_or_skip_empty(self) -> None:
        test = script(["ab", "cd"])
        test.handle(" ", 1)
        self.assertIsNone(test.started_at)
        test.handle("a", 2)
        test.handle("b", 3)
        test.handle(" ", 4)
        test.handle(" ", 5)
        self.assertEqual(test.index, 1)
        self.assertEqual(test.typed[1], "")

    def test_backspace_into_wrong_word_only(self) -> None:
        test = script(["ab", "cd"])
        test.handle("a", 1)
        test.handle("x", 2)
        test.handle(" ", 3)
        test.handle("backspace", 4)
        self.assertEqual(test.index, 0)
        self.assertEqual(test.typed[0], "ax")
        self.assertEqual(test.submitted, 0)
        test.handle("backspace", 5)
        test.handle("b", 6)
        test.handle(" ", 7)
        test.handle("backspace", 8)
        self.assertEqual(test.index, 1)
        self.assertEqual(test.typed[0], "ab")

    def test_english_waits_for_space_until_last_word(self) -> None:
        test = script(["ab", "cd"])
        test.handle("a", 1)
        test.handle("b", 2)
        self.assertEqual(test.index, 0)
        self.assertFalse(test.finished)

    def test_chinese_advances_without_space(self) -> None:
        test = TypingTest(
            Config("zh", "words", 30, 2, True),
            random.Random(0),
            words=[Word("时间", "shi2 jian1"), Word("工作", "gong1 zuo4")],
        )
        test.handle("时", 1)
        test.handle("间", 2)
        self.assertEqual(test.index, 1)
        test.handle(" ", 2.2)
        self.assertEqual(test.index, 1)
        self.assertEqual(test.typed[1], "")
        test.handle("工", 3)
        test.handle("作", 4)
        self.assertTrue(test.finished)
        self.assertEqual(test.correct_chars(), 4)
        self.assertEqual(test.incorrect_presses, 0)
        self.assertEqual(sum(delta for _, delta in test.events), 4)

    def test_time_limit_rejects_late_key(self) -> None:
        test = TypingTest(
            Config("en", "time", 2, 25, False),
            random.Random(0),
            words=[Word("hello", ""), Word("world", "")],
        )
        test.handle("h", 0.0)
        test.handle("e", 0.2)
        test.handle("x", 3.0)
        self.assertTrue(test.finished)
        self.assertEqual(test.typed[0], "he")
        self.assertAlmostEqual(test.stats(9).elapsed, 2.0)

    def test_fuzz_invariants(self) -> None:
        rng = random.Random(7)
        test = TypingTest(Config("zh", "time", 30, 25, False), random.Random(1))
        alphabet = list("abcdefghijklmnopqrstuvwxyz ")
        alphabet.extend(ch for word in test.words[:30] for ch in word.text)
        now = 1000.0
        for _ in range(240):
            key = alphabet[rng.randrange(len(alphabet))]
            if rng.random() < 0.15:
                key = "backspace"
            now += 0.05 + rng.random() * 0.2
            test.handle(key, now)
            stats = test.stats(now)
            self.assertGreaterEqual(stats.wpm, 0)
            self.assertAlmostEqual(stats.cpm, stats.wpm * 5)
            self.assertAlmostEqual(stats.accuracy + stats.error_rate, 100)
            self.assertGreaterEqual(stats.correct_chars, 0)
            self.assertEqual(sum(delta for _, delta in test.events), stats.correct_chars)
            if stats.consistency is not None:
                self.assertGreaterEqual(stats.consistency, 0)
                self.assertLessEqual(stats.consistency, 100)
            if test.finished:
                break


class LayoutTests(unittest.TestCase):
    def test_caret_follows_typing(self) -> None:
        glyphs = build_glyphs(["ab", "cd"], ["", ""], 0)
        self.assertEqual((glyphs[0].ch, glyphs[0].style, glyphs[0].caret), ("a", "pending", True))
        self.assertFalse(glyphs[1].caret)

        glyphs = build_glyphs(["ab", "cd"], ["a", ""], 0)
        self.assertEqual(glyphs[0].style, "ok")
        self.assertTrue(glyphs[1].caret and glyphs[1].ch == "b")

        glyphs = build_glyphs(["ab", "cd"], ["ab", ""], 0)
        caret = next(glyph for glyph in glyphs if glyph.caret)
        self.assertEqual(caret.ch, " ")
        self.assertEqual(glyphs[-1].style, "dim")

    def test_submitted_word_marks_misses(self) -> None:
        glyphs = build_glyphs(["ab", "cd"], ["a", ""], 1)
        self.assertEqual([(g.ch, g.style) for g in glyphs[:2]], [("a", "ok"), ("b", "bad")])

    def test_chinese_words_wrap_whole(self) -> None:
        self.assertEqual(char_width("字"), 2)
        glyphs = build_glyphs(["时间", "工作"], ["", ""], 0)
        lines = wrap_glyphs(glyphs, 6)
        self.assertEqual("".join(g.ch for g in lines[0]), "时间")
        self.assertEqual("".join(g.ch for g in lines[1]), "工作")

    def test_chart_peak_is_taller(self) -> None:
        rows = column_chart([0, 10, 5], 3)
        self.assertEqual(len(rows), 3)
        self.assertEqual(len(rows[0]), 3)
        self.assertNotEqual(rows[0][1], " ")
        self.assertEqual(rows[0][0], " ")


class CommandTests(unittest.TestCase):
    def test_help(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "typingtest", "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("中文", result.stdout)

    def test_refuses_pipe(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "typingtest"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("终端", result.stderr)


if __name__ == "__main__":
    unittest.main()
