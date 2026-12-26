"""Python counterparts use code points and exact integer sums."""
import unicodedata


def is_palindrome(text: str) -> bool:
    left, right = 0, len(text) - 1
    while left < right:
        if text[left] != text[right]:
            return False
        left += 1
        right -= 1
    return True


def compact_sorted(values: list[int]) -> int:
    if any(values[i - 1] > values[i] for i in range(1, len(values))):
        raise ValueError('input must be sorted')
    write = 0
    for value in values:
        if write == 0 or value != values[write - 1]:
            values[write] = value
            write += 1
    return write


def min_length_at_least(values: list[int], target: int) -> int:
    if target <= 0 or any(value < 0 for value in values):
        raise ValueError('positive target and nonnegative values required')
    left = total = best = 0
    for right, value in enumerate(values):
        total += value
        while total >= target:
            length = right - left + 1
            best = length if best == 0 else min(best, length)
            total -= values[left]
            left += 1
    return best


def anagram(first: str, second: str, *, normalize_nfc: bool = False) -> bool:
    if normalize_nfc:
        first, second = (unicodedata.normalize('NFC', text) for text in (first, second))
    counts: dict[str, int] = {}
    for symbol in first:
        counts[symbol] = counts.get(symbol, 0) + 1
    for symbol in second:
        counts[symbol] = counts.get(symbol, 0) - 1
    return all(count == 0 for count in counts.values())


if __name__ == '__main__':
    assert is_palindrome('😀a😀')
    values = [1, 1, 2, 2, 3]
    length = compact_sorted(values)
    assert length == 3 and values[:length] == [1, 2, 3] and len(values) == 5
    assert min_length_at_least([2, 3, 1, 2, 4, 3], 7) == 2
    assert not anagram('é', 'e\u0301')
    assert anagram('é', 'e\u0301', normalize_nfc=True)
    print('Five Python representation/algorithm assertions passed.')
