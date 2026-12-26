"""Checked reference and optimized algorithms for the problem-solving chapter."""
from collections.abc import Sequence


def two_sum_reference(values: Sequence[int], target: int) -> tuple[int, int] | None:
    """Earliest closing index j, then earliest matching i < j; no mutation."""
    for j in range(len(values)):
        for i in range(j):
            if values[i] + values[j] == target:
                return i, j
    return None


def two_sum(values: Sequence[int], target: int) -> tuple[int, int] | None:
    """Same deterministic policy as the reference; integer arithmetic is exact."""
    earliest: dict[int, int] = {}
    for j, value in enumerate(values):
        i = earliest.get(target - value)
        if i is not None:
            return i, j
        earliest.setdefault(value, j)
    return None


def longest_unique_reference(text: str) -> int:
    """Independent exhaustive substring reference, measured in Python code points."""
    return max((end - start for start in range(len(text) + 1)
                for end in range(start, len(text) + 1)
                if len(set(text[start:end])) == end - start), default=0)


def longest_unique(text: str) -> int:
    """Set window: every code point enters and leaves at most once."""
    seen: set[str] = set()
    left = best = 0
    for right, character in enumerate(text):
        while character in seen:
            seen.remove(text[left])
            left += 1
        seen.add(character)
        best = max(best, right - left + 1)
    return best


def longest_unique_jump(text: str) -> int:
    """Last-seen version; left never moves backwards."""
    last: dict[str, int] = {}
    left = best = 0
    for right, character in enumerate(text):
        left = max(left, last.get(character, -1) + 1)
        last[character] = right
        best = max(best, right - left + 1)
    return best


def trace_unique(text: str) -> list[dict]:
    """Teaching trace of the set implementation, not used by its reference."""
    seen: set[str] = set()
    left = best = 0
    rows = []
    for right, character in enumerate(text):
        removed = []
        while character in seen:
            removed.append(text[left])
            seen.remove(text[left])
            left += 1
        seen.add(character)
        best = max(best, right - left + 1)
        rows.append(dict(right=right, character=character, removed=removed,
                         left=left, window=text[left:right + 1], best=best))
    return rows


if __name__ == '__main__':
    assert two_sum([-1, -2, -3], -4) == (0, 2)
    assert two_sum([3, 3], 6) == (0, 1)
    assert two_sum([3], 6) is None
    assert longest_unique('abba') == longest_unique_jump('abba') == 2
    assert longest_unique('😀a😀') == 2
    print('Five worked-example assertions passed.')
