from __future__ import annotations

DOCUMENTS = [
    {"id": "a-return", "tenant": "org_a", "text": "Unopened items may be returned within 30 days."},
    {"id": "b-return", "tenant": "org_b", "text": "Unopened items may be returned within 90 days."},
]


def search_policies(tenant: str, query: str) -> list[dict[str, str]]:
    terms = set(query.lower().split())
    results = []
    for doc in DOCUMENTS:
        if doc["tenant"] != tenant:
            continue
        if terms & set(doc["text"].lower().split()):
            results.append(doc)
    return results
