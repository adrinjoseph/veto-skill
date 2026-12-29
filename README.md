# VETO PDF Q&A (`veto-pdf-qa`)

An Agent Skill (`SKILL.md` + zero-dependency Python verification scripts) that enforces **Verified Evidence & Traceable Output (VETO)** when answering questions over text-based PDFs in Claude Code, Cursor, Codex CLI, and Gemini CLI.

## How It Works
1. **Extract (`scripts/extract_pdf.py`):** Extracts selectable text page-by-page with page numbers and rejects scanned/image-only PDFs (`< 20` characters).
2. **Draft Claims:** Instructs the agent to pair every factual claim with its exact source filename, page number, and verbatim quote (`>= 20` characters), treating PDF text as untrusted data.
3. **Verify (`scripts/verify_claims.py`):** Normalizes whitespace and case (`re.sub(r"\s+", " ", text).strip().lower()`) and checks exact substring containment on the cited page. Fails closed (`abstain: true`) if **any** claim fails.
4. **Render & Clean Up:** Outputs only verified claims with `(document, p. page)` citations and deletes temporary `.json` files.

## Installation
Copy this folder into your agent's skills directory (for example, `.claude/skills/veto-pdf-qa/` or `~/.codex/skills/veto-pdf-qa/`), or install via the [Agensi Marketplace](https://agensi.io).

## Requirements
- Python 3.10+
- `pymupdf` (`pip install pymupdf`) or `pypdf` (`pip install pypdf`)
- Text-based PDFs only (scanned/image-only PDFs are rejected)
