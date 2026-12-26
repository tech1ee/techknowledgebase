"""Create and extract a two-page digital PDF, then run the document QA contract.

Pins: reportlab==4.4.9, pypdf==6.10.0. This is not an OCR/layout benchmark.
"""
import argparse
import hashlib
import json
from pathlib import Path
from reportlab.pdfgen import canvas
from pypdf import PdfReader
from document_qa_lab import answer_return_window, citation_is_current, connect, publish, search


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True, help="new fixture directory")
    folder = parser.parse_args().output
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "returns-policy.pdf"
    if path.exists():
        raise FileExistsError("choose a fresh fixture directory; existing PDF will not be overwritten")
    pdf = canvas.Canvas(str(path), pagesize=(612, 792), invariant=1)
    pdf.setTitle("Synthetic returns policy — document QA fixture")
    for label, rule, note in [
        ("A", "Unopened return window: 30 days.", "This synthetic policy is for software tests only."),
        ("B", "Opened return window: 7 days.", "International damage claims require review."),
    ]:
        pdf.setFont("Helvetica-Bold", 20)
        pdf.drawString(48, 730, "Returns policy")
        pdf.setFont("Helvetica", 14)
        pdf.drawString(48, 670, rule)
        pdf.setFont("Helvetica", 11)
        pdf.drawString(48, 630, note)
        pdf.drawString(48, 40, "Printed page " + label)
        pdf.showPage()
    pdf.save()
    reader = PdfReader(path)
    assert len(reader.pages) == 2
    # Deliberately simple fixture: each nonempty extracted line is a paragraph.
    # Offsets refer to this normalized extraction, not PDF byte offsets.
    pages = ["\n\n".join(line.strip() for line in (p.extract_text() or "").splitlines()
                        if line.strip()) for p in reader.pages]
    raw = path.read_bytes()
    db = connect()
    try:
        publish(db, "fixture-shop", "returns", raw, pages,
                parser="pypdf-6.10.0:nonempty-line-paragraph-v1")
        answer = answer_return_window(db, "fixture-shop", opened=True)
        assert answer["status"] == "answered" and answer["days"] == 7
        assert answer["citations"][0]["page"] == 2
        for citation in search(db, "fixture-shop", "return"):
            assert citation_is_current(db, "fixture-shop", citation)
            assert pages[citation.page - 1][citation.start:citation.end] == citation.quote
        report = {"pdf": path.name, "sha256": hashlib.sha256(raw).hexdigest(),
                  "pages": len(pages), "answer": answer, "scope": "digital single-column fixture only"}
        (folder / "evidence.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
