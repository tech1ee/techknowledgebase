"""Check that the published Kotlin excerpts match the runnable example module."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
article = ROOT / "programming/03-code-quality/code-smells.md"
module = ROOT / "programming/03-code-quality/CodeSmellExamples.kt"
text = article.read_text(encoding="utf-8")
blocks = re.findall(r"```kotlin\n(.*?)\n```", text, re.DOTALL)
assert len(blocks) == 5, f"expected five Kotlin excerpts, found {len(blocks)}"
expected = "\n\n".join(blocks)
actual = module.read_text(encoding="utf-8")
assert actual.startswith(expected + "\n\nfun main()"), "module excerpts differ from the article"
for stale in ("a value class removes primitive obsession automatically", "sealed classes replace every switch"):
    assert stale.casefold() not in text.casefold(), f"unqualified claim remains: {stale}"
assert "zero overhead” is too broad as a performance promise" in text
for required in ("not a runtime failure", "when it prevents a real mistake", "Counterexamples", "do not establish that the parameters belong together"):
    assert required.casefold() in text.casefold(), f"missing learning point: {required}"
print("Code-smell article/module alignment passed: 5 excerpts; qualified claims and counterexamples present")
