"""打字过程：组词、按键、回退，以及成绩结算。"""

from __future__ import annotations

import random

from typingtest.stats import Stats, consistency_of, rates, wpm_series
from typingtest.text import char_width
from typingtest.words import Word, generate_words


class Config:
    def __init__(
        self,
        language: str = "en",
        mode: str = "time",
        duration: int = 30,
        word_count: int = 25,
        pinyin: bool = False,
    ) -> None:
        self.language = language
        self.mode = mode
        self.duration = duration
        self.word_count = word_count
        self.pinyin = pinyin

    def label(self) -> str:
        lang = "English" if self.language == "en" else "中文"
        if self.mode == "time":
            return f"{lang}  ·  {self.duration} 秒"
        return f"{lang}  ·  {self.word_count} 词"


def matching(target: str, typed: str) -> int:
    """按位置比较，位置对上才算正确字符。多出来的字符不计。"""
    count = 0
    for index, ch in enumerate(typed):
        if index >= len(target):
            break
        if ch == target[index]:
            count += 1
    return count


class TypingTest:
    def __init__(
        self,
        config: Config,
        rng: random.Random | None = None,
        words: list[Word] | None = None,
    ) -> None:
        self.config = config
        self.rng = rng or random.Random()
        self.recent: list[str] = []
        self.typed: list[str] = []
        self.spaced: list[bool] = []
        self.index = 0
        self.started_at: float | None = None
        self.ended_at: float | None = None
        self.finished = False
        self.correct_presses = 0
        self.incorrect_presses = 0
        self.events: list[tuple[float, int]] = []
        self.samples: list[float] = []
        self.marks: list[float] = []
        self.submitted = 0
        if words is not None:
            self.words = list(words)
            if config.mode == "words":
                self.config = Config(
                    language=config.language,
                    mode=config.mode,
                    duration=config.duration,
                    word_count=len(self.words),
                    pinyin=config.pinyin,
                )
        else:
            self.words = []
        self._ensure_capacity()

    def phase(self) -> str:
        if self.finished:
            return "done"
        if self.started_at is None:
            return "ready"
        return "running"

    def elapsed_at(self, now: float) -> float:
        if self.started_at is None:
            return 0.0
        end = self.ended_at if self.finished else now
        return max(0.0, end - self.started_at)

    def remaining(self, now: float) -> float | None:
        if self.config.mode != "time":
            return None
        return max(0.0, self.config.duration - self.elapsed_at(now))

    def current_hint(self) -> str:
        if self.index >= len(self.words):
            return ""
        return self.words[self.index].hint

    def correct_chars(self) -> int:
        total = 0
        upto = min(self.index, len(self.words))
        for i in range(upto):
            total += matching(self.words[i].text, self.typed[i])
            if self.spaced[i]:
                total += 1
        if self.index < len(self.words):
            total += matching(self.words[self.index].text, self.typed[self.index])
            if self.index < len(self.spaced) and self.spaced[self.index]:
                total += 1
        return total

    def stats(self, now: float) -> Stats:
        elapsed = self.elapsed_at(now)
        chars = self.correct_chars()
        minutes = elapsed / 60.0
        if minutes > 0:
            cpm = chars / minutes
            wpm = cpm / 5.0
        else:
            cpm = 0.0
            wpm = 0.0
        accuracy, error_rate = rates(self.correct_presses, self.incorrect_presses)
        origin = self.started_at if self.started_at is not None else now
        series = wpm_series(self.events, origin, elapsed) if self.started_at is not None else ()
        return Stats(
            wpm=wpm,
            cpm=cpm,
            accuracy=accuracy,
            error_rate=error_rate,
            consistency=consistency_of(self.samples),
            elapsed=elapsed,
            correct_chars=chars,
            correct_keystrokes=self.correct_presses,
            incorrect_keystrokes=self.incorrect_presses,
            submitted_words=self.submitted,
            series=series,
        )

    def tick(self, now: float) -> None:
        if self.finished or self.started_at is None:
            return
        if self._expired(now):
            self.finish(self.started_at + self.config.duration)

    def finish(self, now: float) -> None:
        if self.finished:
            return
        self.finished = True
        if self.started_at is None:
            self.started_at = now
            self.ended_at = now
            return
        end = now
        if self.config.mode == "time":
            cap = self.started_at + self.config.duration
            if end > cap:
                end = cap
        self.ended_at = end

    def handle(self, key: str, now: float) -> None:
        if self.finished:
            return
        if self._expired(now):
            started = self.started_at
            if started is not None:
                self.finish(started + self.config.duration)
            return
        if self.index >= len(self.words):
            self._ensure_capacity()
        if self.index >= len(self.words):
            return
        if key == "backspace":
            self._backspace(now)
        elif key == " ":
            self._space(now)
        elif len(key) == 1 and char_width(key) > 0:
            self._type(key, now)
        if not self.finished and self._expired(now):
            started = self.started_at
            if started is not None:
                self.finish(started + self.config.duration)

    def _expired(self, now: float) -> bool:
        if self.config.mode != "time" or self.started_at is None:
            return False
        return now - self.started_at >= self.config.duration

    def _ensure_started(self, now: float) -> None:
        if self.started_at is None:
            self.started_at = now

    def _type(self, ch: str, now: float) -> None:
        word = self.words[self.index].text
        typed = self.typed[self.index]
        if len(typed) >= len(word) + 8:
            self._ensure_started(now)
            self.incorrect_presses += 1
            return
        self._ensure_started(now)
        expected = len(typed) < len(word) and ch == word[len(typed)]
        self.typed[self.index] = typed + ch
        if expected:
            self.correct_presses += 1
            self.events.append((now, 1))
        else:
            self.incorrect_presses += 1
        if self.typed[self.index] == word and self._should_auto():
            self._advance(now, with_space=False)

    def _should_auto(self) -> bool:
        if self.config.language == "zh":
            return True
        return self.config.mode == "words" and self.index + 1 >= self.config.word_count

    def _space(self, now: float) -> None:
        if self.started_at is None:
            return
        if self.typed[self.index] == "":
            return
        self._advance(now, with_space=True)

    def _advance(self, now: float, *, with_space: bool) -> None:
        word = self.words[self.index].text
        typed = self.typed[self.index]
        perfect = typed == word
        if with_space:
            if perfect:
                self.correct_presses += 1
                self.events.append((now, 1))
                self.spaced[self.index] = True
            else:
                self.incorrect_presses += 1
        elif not perfect:
            return
        include_space = self.spaced[self.index]
        self._push_sample(now, word, typed, include_space)
        self.submitted += 1
        done = self.config.mode == "words" and self.index + 1 >= self.config.word_count
        if done:
            self.finish(now)
            return
        self.index += 1
        self._ensure_capacity()

    def _push_sample(self, now: float, target: str, typed: str, include_space: bool) -> None:
        prev = self.started_at if not self.marks else self.marks[-1]
        if prev is None:
            prev = now
        chars = matching(target, typed) + (1 if include_space else 0)
        dt = now - prev
        if dt < 1e-4:
            wpm = 0.0
        else:
            wpm = (chars / 5.0) / (dt / 60.0)
        self.samples.append(wpm)
        self.marks.append(now)

    def _backspace(self, now: float) -> None:
        if self.started_at is None:
            return
        typed = self.typed[self.index]
        if typed:
            word = self.words[self.index].text
            new = typed[:-1]
            last = typed[-1]
            pos = len(new)
            was_correct = pos < len(word) and word[pos] == last
            self.typed[self.index] = new
            if was_correct:
                self.events.append((now, -1))
            return
        self._retreat()

    def _retreat(self) -> None:
        if self.index <= 0:
            return
        prev = self.index - 1
        if self.typed[prev] == self.words[prev].text:
            return
        self.index = prev
        if self.submitted > 0:
            self.submitted -= 1
        if self.samples:
            self.samples.pop()
        if self.marks:
            self.marks.pop()

    def _ensure_capacity(self) -> None:
        if self.config.mode == "words":
            need = self.config.word_count
            if len(self.words) < need:
                self.words.extend(self._take(need - len(self.words)))
        elif len(self.words) < self.index + 50:
            self.words.extend(self._take(80))
        while len(self.typed) < len(self.words):
            self.typed.append("")
            self.spaced.append(False)

    def _take(self, count: int) -> list[Word]:
        return generate_words(self.config.language, count, self.rng, self.recent)
