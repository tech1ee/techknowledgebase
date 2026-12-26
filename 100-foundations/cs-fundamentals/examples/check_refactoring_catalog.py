"""Validate the published refactoring-catalog examples and teaching safeguards."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
article = ROOT / "programming/03-code-quality/refactoring-catalog.md"
module = ROOT / "programming/03-code-quality/RefactoringCatalogExamples.kt"
text = article.read_text(encoding="utf-8")
blocks = re.findall(r"```kotlin\n(.*?)\n```", text, re.DOTALL)
assert len(blocks) == 3, f"expected three Kotlin blocks, got {len(blocks)}"
assert module.read_text(encoding="utf-8") == "\n\n".join(blocks) + "\n"
for required in (
    "not a mathematical proof",
    "The start is included, the end is excluded",
    "extension resolution is static",
    "computed property or function normally recomputes when called",
    "This is valuable when the alternatives are truly closed",
    "absence, invalid state, lookup failure",
    "makes the preference-list order win",
    "read-only `List` interface is not proof of deep immutability",
    "keymap you have",
):
    assert required.casefold() in text.casefold(), f"missing qualification: {required}"
for obsolete in (
    "90% of everyday tasks",
    "more than 2 parameters are always",
    "an IDE refactoring proves behavior is unchanged",
    "sequences are always faster",
    "61 + 17",
    "72 refactorings",
):
    assert obsolete.casefold() not in text.casefold(), f"unsupported claim remains: {obsolete}"
assert text.count("```mermaid") == 2
assert "[[code-smells]]" in text and "[[legacy-code-strategies]]" in text
print("Refactoring catalog alignment and pedagogical qualification checks passed")
