"""Exact search, filtering, and rank fusion with hand-chosen teaching vectors.

Python 3.10+, standard library only. No database, model, or network calls.
"""
from dataclasses import dataclass
from math import isfinite
from embedding_geometry import cosine


@dataclass(frozen=True)
class Document:
    id: str
    tenant: str
    vector: tuple[float, ...]


DOCUMENTS = (
    Document("foreign-a", "shop-b", (1.0, 0.0)),
    Document("foreign-b", "shop-b", (0.999, 0.01)),
    Document("local-a", "shop-a", (0.98, 0.2)),
    Document("local-b", "shop-a", (0.8, 0.6)),
)


def exact_search(documents, query, tenant, k):
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer")
    allowed = [doc for doc in documents if doc.tenant == tenant]
    return sorted(allowed, key=lambda doc: (-cosine(query, doc.vector), doc.id))[:k]


def post_filter_counterexample(documents, query, tenant, candidate_count):
    """Deliberately incomplete approach: globally limit, then filter."""
    candidates = sorted(documents, key=lambda d: (-cosine(query, d.vector), d.id))
    return [d for d in candidates[:candidate_count] if d.tenant == tenant]


def neighbor_recall(found, exact_neighbors):
    reference = set(exact_neighbors)
    if not reference:
        raise ValueError("an empty reference set has no recall in this exercise")
    return len(set(found) & reference) / len(reference)


def reciprocal_rank_fusion(rankings, constant=60.0):
    if isinstance(constant, bool) or not isfinite(constant) or constant <= 0:
        raise ValueError("constant must be positive and finite")
    scores = {}
    for ranking in rankings:
        seen = set()
        unique_rank = 0
        for doc_id in ranking:
            if doc_id in seen:
                continue
            seen.add(doc_id)
            unique_rank += 1
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (constant + unique_rank)
    return sorted(scores, key=lambda doc_id: (-scores[doc_id], doc_id))


if __name__ == "__main__":
    query = (1.0, 0.0)
    exact = exact_search(DOCUMENTS, query, "shop-a", 2)
    filtered = post_filter_counterexample(DOCUMENTS, query, "shop-a", 2)
    print("filter then rank:", [d.id for d in exact])
    print("rank two then filter:", [d.id for d in filtered])
    print("neighbor recall:", neighbor_recall([d.id for d in filtered], [d.id for d in exact]))
    print("fusion:", reciprocal_rank_fusion([["sku", "policy"], ["policy", "faq"]]))
