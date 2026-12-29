import argparse
import json
import os
import sys
from pathlib import Path


def extract_with_pymupdf(pdf_path: Path) -> list[dict]:
    import fitz

    pages = []
    with fitz.open(pdf_path) as doc:
        for idx, page in enumerate(doc, start=1):
            text = page.get_text("text") or ""
            pages.append({"document": pdf_path.name, "page": idx, "text": text})
    return pages


def extract_with_pypdf(pdf_path: Path) -> list[dict]:
    from pypdf import PdfReader

    pages = []
    reader = PdfReader(str(pdf_path))
    for idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append({"document": pdf_path.name, "page": idx, "text": text})
    return pages


def extract_pdf(pdf_path: Path) -> list[dict]:
    if not pdf_path.exists() or not pdf_path.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a .pdf file, got: {pdf_path.name}")

    with open(pdf_path, "rb") as f:
        header = f.read(5)
    if header != b"%PDF-":
        raise ValueError(f"Invalid PDF magic bytes in: {pdf_path.name}")

    try:
        pages = extract_with_pymupdf(pdf_path)
    except ImportError:
        try:
            pages = extract_with_pypdf(pdf_path)
        except ImportError as exc:
            raise RuntimeError(
                "Missing PDF library. Install pymupdf (`pip install pymupdf`) or pypdf (`pip install pypdf`)."
            ) from exc

    total_chars = sum(len(p["text"].strip()) for p in pages)
    if not pages or total_chars < 20:
        raise ValueError(
            f"Scanned or empty PDF detected ({pdf_path.name}): no selectable text found. VETO supports text-based PDFs only."
        )

    return pages


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract page-numbered text from text-based PDFs.")
    parser.add_argument("pdfs", nargs="+", help="One or more PDF file paths.")
    parser.add_argument("-o", "--output", required=True, help="Output JSON file path.")
    args = parser.parse_args()

    all_pages = []
    try:
        for pdf_str in args.pdfs:
            all_pages.extend(extract_pdf(Path(pdf_str)))
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        sys.exit(1)

    os.makedirs(Path(args.output).parent or Path("."), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(all_pages, f, ensure_ascii=False, indent=2)

    print(json.dumps({"ok": True, "pages_extracted": len(all_pages), "output": args.output}))


if __name__ == "__main__":
    main()
