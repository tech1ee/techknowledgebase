"""Pattern-study extensions; existing matching/index companions remain unchanged.
Python positions are code points. Half-open ranges and all empty boundaries are explicit.
"""
from dataclasses import dataclass
from string_models import prefix_function, z_function


def kmp_concatenated(text, pattern):
    if not isinstance(text, str) or not isinstance(pattern, str):
        raise ValueError('string text and pattern required')
    if not pattern:
        return tuple(range(len(text) + 1))
    combined = list(pattern) + [object()] + list(text)
    pi = prefix_function(combined)
    m = len(pattern)
    return tuple(i - m - m for i in range(m + 1, len(combined)) if pi[i] == m)


@dataclass(frozen=True, init=False)
class PrefixHashes:
    """Owned prefix fingerprints. Equal hashes are candidates, not proof of equality."""
    text: str
    base: int
    modulus: int
    hashes: tuple
    powers: tuple

    def __init__(self, text, base=31, modulus=1_000_000_007):
        if not isinstance(text, str):
            raise ValueError('string required')
        if type(base) is not int or type(modulus) is not int or not 0 < base < modulus or modulus < 2:
            raise ValueError('integer 0 < base < modulus and modulus >= 2 required')
        hashes, powers = [0], [1]
        for c in text:
            hashes.append((hashes[-1] * base + ord(c) + 1) % modulus)
            powers.append(powers[-1] * base % modulus)
        for key, value in [('text', text), ('base', base), ('modulus', modulus),
                           ('hashes', tuple(hashes)), ('powers', tuple(powers))]:
            object.__setattr__(self, key, value)

    def _range(self, start, end):
        if any(type(x) is not int for x in (start, end)) or not 0 <= start <= end <= len(self.text):
            raise ValueError('half-open text boundaries required')

    def substring_hash(self, start, end):
        self._range(start, end)
        return (self.hashes[end] - self.hashes[start] * self.powers[end - start]) % self.modulus

    def equal_ranges(self, a, b, c, d):
        self._range(a, b)
        self._range(c, d)
        if b - a != d - c or self.substring_hash(a, b) != self.substring_hash(c, d):
            return False
        return all(self.text[a + i] == self.text[c + i] for i in range(b - a))


def comparison_suffix_array(text):
    """Comparison-sort doubling: O(n log² n) word work, O(n) live slots."""
    if not isinstance(text, str):
        raise ValueError('string required')
    n = len(text)
    sa, rank, width = list(range(n)), [ord(c) for c in text], 1
    while width < n:
        def key(i):
            return rank[i], rank[i + width] if i + width < n else -1
        sa.sort(key=key)
        fresh = [0] * n
        for i in range(1, n):
            fresh[sa[i]] = fresh[sa[i - 1]] + (key(sa[i - 1]) != key(sa[i]))
        rank = fresh
        if rank[sa[-1]] == n - 1:
            break
        width *= 2
    return tuple(sa)


@dataclass(frozen=True, init=False)
class ComparisonSuffixIndex:
    text: str
    sa: tuple
    lcp: tuple

    def __init__(self, text):
        sa = comparison_suffix_array(text)
        n, height = len(text), 0
        rank, lcp = [0] * len(text), [0] * len(text)
        for r, start in enumerate(sa):
            rank[start] = r
        for i in range(n):
            if rank[i] == 0:
                height = 0
                continue
            j = sa[rank[i] - 1]
            while i + height < n and j + height < n and text[i + height] == text[j + height]:
                height += 1
            lcp[rank[i]] = height
            height = max(0, height - 1)
        for k, v in [('text', text), ('sa', sa), ('lcp', tuple(lcp))]:
            object.__setattr__(self, k, v)

    def interval(self, pattern):
        if not isinstance(pattern, str):
            raise ValueError('string pattern required')
        def compare(start):
            for j, c in enumerate(pattern):
                if start + j == len(self.text):
                    return -1
                if self.text[start + j] != c:
                    return -1 if self.text[start + j] < c else 1
            return 0
        bounds = []
        for upper in (False, True):
            lo, hi = 0, len(self.sa)
            while lo < hi:
                mid = (lo + hi) // 2
                c = compare(self.sa[mid])
                if c < 0 or upper and c == 0:
                    lo = mid + 1
                else:
                    hi = mid
            bounds.append(lo)
        return tuple(bounds)

    def find_all(self, pattern, *, text_order=False):
        if not isinstance(pattern, str) or type(text_order) is not bool:
            raise ValueError('string pattern and Boolean output policy required')
        if not pattern:
            return tuple(range(len(self.text) + 1))
        lo, hi = self.interval(pattern)
        hits = self.sa[lo:hi]
        return tuple(sorted(hits)) if text_order else hits

    def find_any(self, pattern):
        if not isinstance(pattern, str):
            raise ValueError('string pattern required')
        if not pattern:
            return 0
        lo, hi = self.interval(pattern)
        return self.sa[lo] if lo < hi else -1

    def distinct_count(self):
        return len(self.text) * (len(self.text) + 1) // 2 - sum(self.lcp)

    def longest_repeated(self):
        length = max(self.lcp, default=0)
        if not length:
            return ''
        r = self.lcp.index(length)
        return self.text[self.sa[r]:self.sa[r] + length]


def transformed_radii(text):
    if not isinstance(text, str):
        raise ValueError('string required')
    # Both compared positions have the same parity. Literal # is allowed in text.
    tokens = ['#']
    for c in text:
        tokens.extend((c, '#'))
    radii = [0] * len(tokens)
    centre = right = 0
    for i in range(len(tokens)):
        if i < right:
            radii[i] = min(right - i, radii[2 * centre - i])
        while (i - radii[i] - 1 >= 0 and i + radii[i] + 1 < len(tokens)
               and tokens[i - radii[i] - 1] == tokens[i + radii[i] + 1]):
            radii[i] += 1
        if i + radii[i] > right:
            centre, right = i, i + radii[i]
    return tuple(radii)


def longest_palindrome(text):
    radii = transformed_radii(text)
    radius = max(radii)
    centre = radii.index(radius)
    start = (centre - radius) // 2
    return text[start:start + radius]


def count_palindromes(text):
    return sum((radius + 1) // 2 for radius in transformed_radii(text))


def repeated_substring_pattern(text):
    if not isinstance(text, str):
        raise ValueError('string required')
    z = z_function(text)
    return any(len(text) % i == 0 and i + z[i] == len(text) for i in range(1, len(text)))


if __name__ == '__main__':
    assert kmp_concatenated('aa#a', 'a') == (0, 1, 3)
    assert kmp_concatenated('a', '#a') == ()
    assert kmp_concatenated('', '') == (0,)
    h = PrefixHashes('abba', 1, 2)
    assert h.substring_hash(0, 2) == h.substring_hash(2, 4)
    assert not h.equal_ranges(0, 2, 2, 4)
    index = ComparisonSuffixIndex('banana')
    assert index.sa == (5, 3, 1, 0, 4, 2)
    assert index.lcp == (0, 1, 3, 0, 0, 2)
    assert index.find_all('ana', text_order=True) == (1, 3)
    assert ComparisonSuffixIndex('').longest_repeated() == ''
    assert count_palindromes('aaa') == 6 and longest_palindrome('cbbd') == 'bb'
    print('10 string-pattern model assertions passed')
