"""A bounded evidence-seeking controller, Python 3.10+, no network or model.

Support labels are explicit fixture annotations. They are not an entailment
model. A production system must separately assess claim support.
"""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Evidence:
    id: str
    tenant: str
    version: str
    supports: frozenset[str]
    text: str


@dataclass(frozen=True)
class Search:
    query: str


@dataclass(frozen=True)
class Finish:
    source_ids: tuple[str, ...]


@dataclass(frozen=True)
class State:
    evidence: tuple[Evidence, ...]
    missing: frozenset[str]
    attempted_queries: tuple[str, ...]


@dataclass(frozen=True)
class Result:
    status: str
    evidence: tuple[Evidence, ...]
    missing: frozenset[str]
    queries: tuple[str, ...]


class SearchUnavailable(RuntimeError):
    pass


def run(planner: Callable[[State], Search | Finish], retriever, *, tenant: str,
        required: frozenset[str], expected_versions: dict[str, str],
        max_searches: int = 2) -> Result:
    if not required or type(max_searches) is not int or max_searches < 0:
        raise ValueError("nonempty requirements and a nonnegative integer budget required")
    evidence: dict[str, Evidence] = {}
    queries: list[str] = []

    def missing(records):
        supplied = frozenset().union(*(record.supports for record in records))
        return required - supplied

    def result(status, records=None):
        selected = tuple(evidence.values()) if records is None else tuple(records)
        return Result(status, selected, missing(selected), tuple(queries))

    # At most one planning turn after the search budget has been spent.
    for _ in range(max_searches + 1):
        state = State(tuple(evidence.values()), missing(evidence.values()), tuple(queries))
        decision = planner(state)
        if isinstance(decision, Finish):
            if any(source_id not in evidence for source_id in decision.source_ids):
                return result("invalid_citation")
            selected = [evidence[i] for i in dict.fromkeys(decision.source_ids)]
            return result("ready" if not missing(selected) else "insufficient_evidence", selected)
        if not isinstance(decision, Search) or not isinstance(decision.query, str):
            return result("invalid_plan")
        query = " ".join(decision.query.casefold().split())
        if not query or len(query) > 300:
            return result("invalid_plan")
        if query in queries:
            return result("repeated_query")
        if len(queries) == max_searches:
            return result("budget_exhausted")
        queries.append(query)
        try:
            # The retriever must enforce access before it reads/returns private text.
            # The controller checks again before admitting material to planner state.
            candidates = retriever(query, tenant)
        except SearchUnavailable:
            return result("retrieval_unavailable")
        for item in candidates:
            if item.tenant != tenant or expected_versions.get(item.id) != item.version:
                continue
            if item.id in evidence and item != evidence[item.id]:
                return result("source_conflict")
            evidence[item.id] = item
    return result("budget_exhausted")


FIXTURE = (
    Evidence("old", "shop-a", "v1", frozenset({"old_rule"}), "Opened items: 14 days."),
    Evidence("new", "shop-a", "v2", frozenset({"new_rule"}), "Opened items: support review."),
)


def retrieve(query, tenant):
    return [item for item in FIXTURE if item.tenant == tenant and item.id in query.split()]


def planner(state):
    if "old_rule" in state.missing:
        return Search("old policy")
    if "new_rule" in state.missing:
        return Search("new policy")
    return Finish(tuple(item.id for item in state.evidence))


if __name__ == "__main__":
    outcome = run(planner, retrieve, tenant="shop-a",
                  required=frozenset({"old_rule", "new_rule"}),
                  expected_versions={"old": "v1", "new": "v2"})
    print("status:", outcome.status)
    print("queries:", outcome.queries)
    print("evidence:", tuple(item.id for item in outcome.evidence))
    print("missing:", sorted(outcome.missing))
