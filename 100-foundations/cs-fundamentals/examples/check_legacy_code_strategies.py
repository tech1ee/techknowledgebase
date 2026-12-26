"""Check published legacy-code examples, interop sample, and learning safeguards."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
article = ROOT / "programming/03-code-quality/legacy-code-strategies.md"
kotlin = ROOT / "programming/03-code-quality/LegacyCodeExamples.kt"
java = ROOT / "programming/03-code-quality/LegacyJavaClient.java"
text = article.read_text(encoding="utf-8")
k_blocks = re.findall(r"```kotlin\n(.*?)\n```", text, re.DOTALL)
j_blocks = re.findall(r"```java\n(.*?)\n```", text, re.DOTALL)
assert len(k_blocks) == 1 and len(j_blocks) == 1
assert kotlin.read_text(encoding="utf-8") == k_blocks[0] + "\n"
assert java.read_text(encoding="utf-8") == j_blocks[0] + "\n"
for required in (
    "not a verdict",
    "baseline, not a product requirement",
    "A dependency-injection container is not itself a linker seam",
    "not preprocessing",
    "Never shadow-execute a payment",
    "There is no universal safe order",
):
    assert required.casefold() in text.casefold(), f"missing qualification: {required}"
for obsolete in (
    "extension functions are unique to kotlin",
    "constructor injection is unique to kotlin",
    "preprocessing seam (feature flags)",
    "@jvmstatic, @jvmoverloads, @jvmfield are required",
):
    assert obsolete.casefold() not in text.casefold(), f"obsolete claim remains: {obsolete}"
print("Legacy-code article/module alignment passed: Kotlin and Java excerpts match; migration and safety qualifications present")
