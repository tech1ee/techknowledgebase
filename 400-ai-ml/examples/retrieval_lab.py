"""Python 3.10+: deterministic retrieval exercise; no model or network calls."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Document:
    id: str
    tenant: str
    text: str


DOCUMENTS = (
    Document("returns-v2", "shop-a", "Unopened items: return within 30 days."),
    Document("opened-v2", "shop-a", "Opened items: contact support before return."),
    Document("private-v1", "shop-b", "Unopened items: return within 90 days."),
)


def terms(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.casefold()))


def retrieve(query: str, tenant: str, limit: int = 2) -> list[Document]:
    if limit < 1:
        raise ValueError("limit must be positive")
    query_terms = terms(query)
    # In a real service tenant comes from authenticated server-side identity.
    allowed = [doc for doc in DOCUMENTS if doc.tenant == tenant]
    ranked = [(len(query_terms & terms(doc.text)), doc) for doc in allowed]
    ranked.sort(key=lambda pair: (-pair[0], pair[1].id))
    return [doc for score, doc in ranked if score > 0][:limit]


def evidence(query: str, tenant: str) -> list[dict[str, str]]:
    return [{"id": doc.id, "text": doc.text} for doc in retrieve(query, tenant)]


def recall_at_k(found: list[str], relevant: set[str], k: int) -> float:
    if k < 1:
        raise ValueError("k must be positive")
    if not relevant:
        raise ValueError("recall is undefined here without relevant documents")
    return len(set(found[:k]) & relevant) / len(relevant)


def validate_answer(answer: object, allowed_ids: set[str]) -> dict:
    # Shape, citation membership and factual support are separate checks.
    if not isinstance(answer, dict) or set(answer) != {"text", "source_ids"}:
        raise ValueError("unexpected answer shape")
    if not isinstance(answer["text"], str) or not answer["text"].strip():
        raise ValueError("text must be nonempty")
    ids = answer["source_ids"]
    if not isinstance(ids, list) or not ids or any(not isinstance(x, str) for x in ids):
        raise ValueError("source_ids must be a nonempty list of strings")
    if not set(ids) <= allowed_ids:
        raise ValueError("unknown or unauthorized citation")
    return answer


if __name__ == "__main__":
    hits = retrieve("unopened return", "shop-a")
    print([doc.id for doc in hits])
    print(recall_at_k([doc.id for doc in hits], {"returns-v2"}, 1))
    print(retrieve("warranty", "shop-a"))
