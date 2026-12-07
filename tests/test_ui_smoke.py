"""在伪终端里把一场词数测试打完。"""

from __future__ import annotations

import locale
import os
import random
import re
import struct
import subprocess
import sys
import time
import unittest
from pathlib import Path

import fcntl
import pty
import termios

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07|\x1b.")


def visible(data: bytes) -> str:
    text = data.decode("utf-8", "replace")
    return ANSI.sub("", text)


class Pty:
    def __init__(self, args: list[str]) -> None:
        master, slave = pty.openpty()
        winsize = struct.pack("HHHH", 36, 110, 0, 0)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, winsize)
        env = os.environ.copy()
        env.update(
            {
                "TERM": "xterm-256color",
                "LANG": "zh_CN.UTF-8",
                "LC_ALL": "zh_CN.UTF-8",
                "ESCDELAY": "25",
                "PYTHONUNBUFFERED": "1",
            }
        )
        self.master = master
        self.buf = bytearray()
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "typingtest", *args],
            stdin=slave,
            stdout=slave,
            stderr=subprocess.STDOUT,
            env=env,
            cwd=ROOT,
            start_new_session=True,
        )
        os.close(slave)

    def drain(self, seconds: float) -> None:
        end = time.perf_counter() + seconds
        while time.perf_counter() < end:
            timeout = max(0.0, end - time.perf_counter())
            ready, _, _ = select_read(self.master, timeout)
            if not ready:
                continue
            try:
                chunk = os.read(self.master, 65536)
            except OSError:
                return
            if not chunk:
                return
            self.buf.extend(chunk)

    def send(self, text: str) -> None:
        os.write(self.master, text.encode("utf-8"))

    def send_slow(self, text: str, delay: float = 0.045) -> None:
        for ch in text:
            self.send(ch)
            self.drain(delay)

    def close(self) -> None:
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait(timeout=2)
        os.close(self.master)


def select_read(fd: int, timeout: float) -> tuple[bool, None, None]:
    import select

    ready, _, _ = select.select([fd], [], [], timeout)
    return (bool(ready), None, None)


class UiSmokeTests(unittest.TestCase):
    def test_english_word_run_reports_perfect_accuracy(self) -> None:
        locale.setlocale(locale.LC_ALL, "zh_CN.UTF-8")
        from typingtest.words import generate_words

        expected = [word.text for word in generate_words("en", 10, random.Random(1))]
        app = Pty(["--start", "--language", "en", "--mode", "words", "--words", "10", "--seed", "1"])
        try:
            app.drain(0.6)
            self.assertIn("WPM", visible(app.buf))
            for word in expected[:-1]:
                app.send_slow(word + " ")
            app.send_slow(expected[-1])
            app.drain(0.6)
            screen = visible(app.buf)
            self.assertIn("100.0%", screen)
            self.assertIn("Accuracy", screen)
            self.assertIn("Error Rate", screen)
            self.assertIn("Consistency", screen)
            self.assertIn("CPM", screen)
            app.send("q")
            app.drain(0.4)
            self.assertEqual(app.proc.wait(timeout=2), 0)
        except Exception:
            print(visible(app.buf)[-2000:])
            raise
        finally:
            app.close()

    def test_chinese_word_run(self) -> None:
        locale.setlocale(locale.LC_ALL, "zh_CN.UTF-8")
        from typingtest.words import generate_words

        words = generate_words("zh", 10, random.Random(2))
        expected = [word.text for word in words]
        app = Pty(
            ["--start", "--language", "zh", "--mode", "words", "--words", "10", "--seed", "2", "--pinyin"]
        )
        try:
            app.drain(0.6)
            screen = visible(app.buf)
            self.assertIn("WPM", screen)
            self.assertIn(words[0].hint.split()[0], screen)
            for word in expected:
                app.send_slow(word, delay=0.06)
            app.drain(0.6)
            screen = visible(app.buf)
            self.assertIn("100.0%", screen)
            app.send("q")
            app.drain(0.4)
            self.assertEqual(app.proc.wait(timeout=2), 0)
        except Exception:
            print(visible(app.buf)[-2000:])
            raise
        finally:
            app.close()


if __name__ == "__main__":
    unittest.main()
