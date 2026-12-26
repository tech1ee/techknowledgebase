"""Static half-open integer range sums and explicitly counted arithmetic work.
Counts describe this teaching model, not timings or arbitrary-precision bit cost.
"""
from dataclasses import dataclass

def checked_values(values):
    values = tuple(values)
    if any(type(value) is not int for value in values):
        raise TypeError('exact integers required')
    return values

def checked_range(left, right, size):
    if type(left) is not int or type(right) is not int:
        raise TypeError('integer indices required')
    if not 0 <= left <= right <= size:
        raise ValueError('range must satisfy 0 <= left <= right <= size')

@dataclass(frozen=True)
class RangeTotals:
    prefix: tuple[int, ...]

    @classmethod
    def build(cls, values):
        values = checked_values(values)
        prefix = [0]
        for value in values:
            prefix.append(prefix[-1] + value)
        return cls(tuple(prefix))

    def query(self, left, right):
        checked_range(left, right, len(self.prefix) - 1)
        return self.prefix[right] - self.prefix[left]

def compare_queries(values, queries):
    values = checked_values(values)
    queries = tuple(tuple(pair) for pair in queries)
    for pair in queries:
        if len(pair) != 2:
            raise ValueError('each query needs two endpoints')
        checked_range(*pair, len(values))
    naive = []
    visits = 0
    for left, right in queries:
        total = 0
        for index in range(left, right):
            total += values[index]
            visits += 1
        naive.append(total)
    index = RangeTotals.build(values)
    indexed = [index.query(left, right) for left, right in queries]
    assert naive == indexed
    return {
        'answers': indexed,
        'input_values': len(values),
        'queries': len(queries),
        'naive_value_visits_and_additions': visits,
        'prefix_build_additions': len(values),
        'prefix_query_subtractions': len(queries),
        'stored_prefix_values': len(index.prefix),
    }

if __name__ == '__main__':
    report = compare_queries([3, 1, 4, 1, 5], [(0, 5), (1, 4), (2, 2)])
    assert report['answers'] == [14, 6, 0]
    assert report['naive_value_visits_and_additions'] == 8
    assert report['prefix_build_additions'] == 5
    print(report)
