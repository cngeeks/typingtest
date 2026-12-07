"""WPM、CPM、准确率、错误率、稳定性和每秒速度。"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Stats:
    wpm: float
    cpm: float
    accuracy: float
    error_rate: float
    consistency: float | None
    elapsed: float
    correct_chars: int
    correct_keystrokes: int
    incorrect_keystrokes: int
    submitted_words: int
    series: tuple[float, ...]


def rates(correct: int, incorrect: int) -> tuple[float, float]:
    """准确率和错误率互补，单位是百分比。没有按键时视为 100% / 0%。"""
    total = correct + incorrect
    if total <= 0:
        return 100.0, 0.0
    accuracy = correct / total * 100.0
    return accuracy, 100.0 - accuracy


def consistency_of(samples: list[float]) -> float | None:
    """各词瞬时 WPM 的稳定程度，0 到 100。样本少于 2 个时没有意义。

    使用总体标准差：100 - (stdev / mean) * 100，再夹到 0..100。
    """
    if len(samples) < 2:
        return None
    mean = sum(samples) / len(samples)
    if mean <= 1e-9:
        return None
    variance = sum((sample - mean) ** 2 for sample in samples) / len(samples)
    stdev = math.sqrt(variance)
    value = 100.0 - (stdev / mean) * 100.0
    return max(0.0, min(100.0, value))


def wpm_series(
    events: list[tuple[float, int]],
    origin: float,
    elapsed: float,
) -> tuple[float, ...]:
    """按秒切分正确字符增量，换算成每秒 WPM。最后不足一秒的桶按实际时长归一。"""
    if elapsed <= 1e-9:
        return ()
    buckets = max(1, math.ceil(elapsed - 1e-12))
    buckets = min(buckets, 3600)
    counts = [0] * buckets
    end = origin + elapsed
    for timestamp, delta in events:
        if timestamp < origin - 1e-12 or timestamp > end + 1e-9:
            continue
        if timestamp >= end - 1e-12:
            index = buckets - 1
        else:
            index = int((timestamp - origin) // 1)
            if index >= buckets:
                index = buckets - 1
            elif index < 0:
                index = 0
        counts[index] += delta
    series: list[float] = []
    for index, chars in enumerate(counts):
        start = origin + index
        stop = min(origin + index + 1, end)
        duration = stop - start
        if duration <= 1e-9:
            continue
        series.append(max(0.0, chars / duration * 60.0 / 5.0))
    return tuple(series)


def downsample(values: list[float], limit: int) -> list[float]:
    if limit <= 0 or not values:
        return []
    if len(values) <= limit:
        return list(values)
    size = len(values) / limit
    out: list[float] = []
    for index in range(limit):
        start = int(index * size)
        stop = min(len(values), max(start + 1, int((index + 1) * size)))
        chunk = values[start:stop]
        out.append(sum(chunk) / len(chunk))
    return out
