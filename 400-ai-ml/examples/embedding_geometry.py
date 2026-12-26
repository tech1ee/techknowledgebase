"""Python 3.10+: embedding geometry with hand-chosen vectors, not a model."""
from math import fsum, hypot, isfinite
from typing import Callable, Sequence

Vector = Sequence[float]


def checked(vector: Vector) -> tuple[float, ...]:
    if not vector:
        raise ValueError("a vector must have at least one coordinate")
    values = tuple(float(value) for value in vector)
    if not all(isfinite(value) for value in values):
        raise ValueError("coordinates must be finite")
    return values


def dot(a: Vector, b: Vector) -> float:
    left, right = checked(a), checked(b)
    if len(left) != len(right):
        raise ValueError("vectors must have the same dimension")
    result = fsum(x * y for x, y in zip(left, right))
    if not isfinite(result):
        raise ValueError("dot product exceeds the supported numeric range")
    return result


def normalize(vector: Vector) -> tuple[float, ...]:
    values = checked(vector)
    length = hypot(*values)
    if length == 0 or not isfinite(length):
        raise ValueError("normalization requires a finite, nonzero norm")
    return tuple(value / length for value in values)


def cosine(a: Vector, b: Vector) -> float:
    return dot(normalize(a), normalize(b))


def squared_distance(a: Vector, b: Vector) -> float:
    left, right = checked(a), checked(b)
    if len(left) != len(right):
        raise ValueError("vectors must have the same dimension")
    return fsum((x - y) ** 2 for x, y in zip(left, right))


def rank(query: Vector, documents: dict[str, Vector],
         score: Callable[[Vector, Vector], float]) -> list[str]:
    # A score is larger for a better match; tie-breaking is deterministic.
    return sorted(documents, key=lambda name: (-score(query, documents[name]), name))


if __name__ == "__main__":
    query = (1.0, 0.0)
    documents = {"aligned": (0.9, 0.0), "large_norm": (100.0, 100.0)}
    print("dot:", rank(query, documents, dot))
    print("cosine:", rank(query, documents, cosine))
    for name, vector in documents.items():
        unit_query, unit_doc = normalize(query), normalize(vector)
        print(name, "cosine=", round(cosine(query, vector), 4),
              "squared_L2=", round(squared_distance(unit_query, unit_doc), 4))
    print("negated direction:", cosine(query, (-1.0, 0.0)))
