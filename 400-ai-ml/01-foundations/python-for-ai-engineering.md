---
title: "Python for AI Engineering: Environment Setup, Data Structures, Async HTTP, and Checks"
created: 2026-10-21
modified: 2026-12-26
type: tutorial
status: published
sources_checked: 2026-12-26
tags:
  - topic/programming
  - topic/ai-ml
  - type/tutorial
  - level/beginner
prerequisites: []
related:
  - "../01-foundations/math-and-neural-intuition.md"
  - "../02-core-skills/retrieval-and-rag-foundations.md"
  - "../02-core-skills/ai-api-integration.md"
  - "../../100-foundations/programming/04-testing/testing-fundamentals.md"
primary_sources:
  - title: "Python 3 — Official Tutorial"
    url: https://docs.python.org/3/tutorial/
    accessed: 2026-12-26
  - title: "Python 3 — venv (Virtual Environments)"
    url: https://docs.python.org/3/library/venv.html
    accessed: 2026-12-26
  - title: "Python 3 — json, dataclasses, decimal, asyncio"
    url: https://docs.python.org/3/library/index.html
    accessed: 2026-12-26
  - title: "uv — Fast Python Package and Project Manager"
    url: https://docs.astral.sh/uv/
    accessed: 2026-12-26
lang: en
---

# Python for AI Engineering: Environment Setup, Data Structures, Async HTTP, and Checks

Python is the glue language of modern AI engineering: it prepares prompts and retrieved passages, parses JSON from model APIs, enforces budgets with exact decimal arithmetic, streams responses asynchronously, and runs automated evaluations. You do **not** need to master every corner of Python before building real AI systems—you need a clean local setup, core data structures (`str`, `list`, `dict`, `set`, `dataclass`), explicit JSON/error boundaries, and repeatable tests.

If you are completely new to the terminal, start with this setup section before running the hands-on labs in [Math and Neural Intuition](math-and-neural-intuition.md), [How an LLM Works](llm-fundamentals.md), and [Retrieval and RAG Foundations](../02-core-skills/retrieval-and-rag-foundations.md).

---

## 1. Local Environment Setup (Zero Surprises)

Install **Python 3.11 or later** so every lab in this curriculum runs cleanly—including `sqlite3.Connection.serialize()` used in [Tutorial: RAG Chatbot](../07-tutorials/tutorial-rag-chatbot.md). Check your version from a terminal ([CLI](../ai-glossary.md#cli-command-line-interface)):

```sh
python3 --version
```

Always isolate third-party libraries (such as `numpy`, `httpx`, `openai`, `anthropic`, `google-genai`, or `mcp`) inside a **project virtual environment** so dependencies for one project never break another ([Python `venv` docs](https://docs.python.org/3/library/venv.html)):

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

*(On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Many teams also use [`uv`](https://docs.astral.sh/uv/)—`uv init && uv lock && uv sync`—for fast, reproducible lockfiles.)*

Never paste API keys into source files or git history. Store secrets in environment variables (such as `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY`) or a `.env` file listed in `.gitignore`.

---

## 2. From Text to Values: Building Your First Search Script

A **string** (`str`) holds text. A **list** (`list`) holds an ordered sequence (zero-indexed, so `documents[0]` is the first item). A **dictionary** (`dict`) maps keys to values (`document["text"]`). A **set** (`set`) holds unique items and supports fast intersection (`&`) for finding shared words.

Save this standalone script as `first_search.py` and run `python3 first_search.py` (no external packages or API keys needed):

```python
documents = [
    {"id": "deploy-guide", "text": "Run migrations before rolling out the API pods."},
    {"id": "auth-policy", "text": "Rotate service tokens every 90 days."},
]
query = "migrations"
for document in documents:
    if query in document["text"].lower():
        print(document["id"])
```

It prints `deploy-guide`. Change `query` to `"schema upgrade"` and it prints nothing, even though `"Run migrations"` is conceptually related. That gap is a **retrieval algorithm limitation**, not a Python bug—and it is the exact motivation for [Embeddings](../02-core-skills/embeddings-complete-guide.md) and [Hybrid Search](../ai-glossary.md#hybrid-search).

---

## 3. Functions, Dataclasses, and Explicit Errors

Wrapping logic inside a **function** separates computation from printing so both production code and automated tests can call the exact same behavior. Creating `results = []` inside the function prevents state from leaking across calls:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Document:
    doc_id: str
    tenant_id: str
    text: str


def search_documents(query: str, documents: list[Document], tenant_id: str) -> list[str]:
    query_terms = set(query.lower().split())
    matches: list[str] = []
    for doc in documents:
        if doc.tenant_id != tenant_id:
            continue
        doc_terms = set(doc.text.lower().split())
        if query_terms & doc_terms:
            matches.append(doc.doc_id)
    return matches


corpus = [
    Document("deploy-guide", "team-a", "Run migrations before rolling out API pods"),
    Document("secret-runbook", "team-b", "Run migrations on isolated billing cluster"),
]

assert search_documents("migrations", corpus, tenant_id="team-a") == ["deploy-guide"]
assert search_documents("migrations", corpus, tenant_id="team-b") == ["secret-runbook"]
assert search_documents("schema upgrade", corpus, tenant_id="team-a") == []
```

Notice three habits that carry straight into production AI code:
1. **`@dataclass(frozen=True)`** gives records named fields and immutability instead of fragile untyped dictionaries where a typo like `document["content"]` crashes with `KeyError`.
2. **Type annotations (`query: str -> list[str]`)** help editors, static checkers (`mypy`/`pyright`), and coding agents—but **ordinary Python does NOT validate types at runtime**. Always validate untrusted JSON arriving from a network or LLM response explicitly.
3. **Never swallow real errors into `[]`:** returning an empty list means *"the search ran cleanly and found zero matching records"*, which is completely different from *"the database timed out"* or *"a required key was missing"*.

---

## 4. JSON, Exact Money (`Decimal`), and Async Concurrency

Four standard-library patterns appear in almost every chapter ahead:

- **Safe JSON serialization (`json.dumps` / `json.loads`):** Never build JSON payloads with string concatenation or f-strings—quotes or newlines inside user input or retrieved documents break syntax. Always serialize dicts/lists with `json.dumps(payload, ensure_ascii=False)` and parse responses with `json.loads` plus explicit schema validation ([Structured Outputs and Tools](../03-advanced/structured-outputs-tools.md)).
- **Exact cost accounting (`decimal.Decimal`):** Binary floating-point numbers (`0.1 + 0.2 == 0.30000000000000004`) accumulate drift across millions of token-billing records. Use `Decimal("0.0000025")` or integer micro-cents for cost ledgers and budget gates ([AI Cost Optimization](../05-production/ai-cost-optimization.md)).
- **Concurrent I/O (`asyncio` + `httpx`):** Waiting on five independent web fetches or retrieval calls sequentially multiplies latency by 5×. Python's `asyncio.gather` overlaps network waits without spinning up heavy OS threads—while **bounded semaphores (`asyncio.Semaphore(5)`)** prevent an agent loop from overwhelming downstream APIs.
- **Automated unit tests (`unittest` / `pytest`):** Most labs in `400-ai-ml/examples/` ship with deterministic `unittest` suites (`test_*.py`). Install `numpy` first (required by `test_micro_transformer_lab.py`), then run the suite via `python -m pip install numpy && python3 -m unittest discover -s 400-ai-ml/examples -p 'test_*.py' -v`. See [Testing Fundamentals](../../100-foundations/programming/04-testing/testing-fundamentals.md) and [AI Evaluation Foundations](ai-evaluation-foundations.md).

---

## Where This Breaks

- **Type hints are not input validation:** `def handle(order_id: str)` still accepts `None` or `123` at runtime unless your code (or a validator such as Pydantic) checks it.
- **Concurrency does not remove dependencies:** Running two dependent tool calls concurrently via `asyncio.gather` creates race conditions; only independent I/O operations belong in parallel batches.
- **`assert` statements can be stripped:** Running Python with `-O` disables `assert`; use `assert` in tests and raise explicit `ValueError` or `PermissionError` in production runtime checks.

---

## Check Your Understanding

<details>
<summary>1. Why should a retrieval function return a list instead of printing matches inside the loop?</summary>

A returned value can be tested automatically, passed to a reranker, formatted into JSON, or checked for tenant boundaries. Printing couples computation directly to terminal output.

</details>

<details>
<summary>2. A search for "schema upgrade" returns an empty list on a document mentioning "migrations". How do you tell whether the code is broken?</summary>

Verify literal matches first (`"migrations"` returns `["deploy-guide"]`). When exact words match and paraphrases miss, the Python code is working as written—the limitation is lexical matching, which motivates hybrid BM25 + embedding retrieval.

</details>

<details>
<summary>3. Why use `Decimal` instead of `float` when tracking LLM API spend and token budgets?</summary>

IEEE-754 binary floats cannot represent most decimal fractions exactly (`0.1 + 0.2 != 0.3`). Across thousands of micro-billed token requests, float rounding drift breaks reconciliation and budget caps.

</details>

---

## Sources and Further Reading

- **[Python 3 Official Tutorial](https://docs.python.org/3/tutorial/):** Authoritative reference for data structures, control flow, modules, and error handling.
- **[Python `venv` Documentation](https://docs.python.org/3/library/venv.html) & [`uv` Docs](https://docs.astral.sh/uv/):** Clean virtual environment isolation and fast lockfile-based dependency management.
- **Next in this curriculum:** Build mathematical intuition in [Math and Neural Intuition](math-and-neural-intuition.md), or connect Python to remote model endpoints in [AI API Integration](../02-core-skills/ai-api-integration.md).
