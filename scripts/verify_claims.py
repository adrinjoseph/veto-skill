import argparse
import json
import re
import sys
from pathlib import Path


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def verify_payload(
    pages_data: list[dict],
    claims_payload: dict,
    min_quote_chars: int = 20,
) -> dict:
    if not isinstance(claims_payload, dict):
        return {"abstain": True, "verified_claims": [], "reason": "Invalid JSON root: expected object."}

    if claims_payload.get("abstain") is True:
        return {"abstain": True, "verified_claims": [], "reason": "Model abstained."}

    claims = claims_payload.get("claims")
    if not isinstance(claims, list) or len(claims) == 0:
        return {"abstain": True, "verified_claims": [], "reason": "Zero claims supplied."}

    page_index: dict[tuple[str, int], str] = {}
    for entry in pages_data:
        doc = entry.get("document")
        page = entry.get("page")
        text = entry.get("text", "")
        if isinstance(doc, str) and isinstance(page, int):
            page_index[(doc, page)] = normalize_text(text)

    verified_claims = []
    for idx, claim in enumerate(claims, start=1):
        if not isinstance(claim, dict):
            return {"abstain": True, "verified_claims": [], "reason": f"Claim {idx} is not an object."}

        text = claim.get("text")
        doc = claim.get("document")
        page = claim.get("page")
        quote = claim.get("quote")

        if not isinstance(text, str) or not text.strip():
            return {"abstain": True, "verified_claims": [], "reason": f"Claim {idx} missing claim text."}
        if not isinstance(doc, str) or not isinstance(page, int):
            return {"abstain": True, "verified_claims": [], "reason": f"Claim {idx} missing valid document/page."}
        if not isinstance(quote, str):
            return {"abstain": True, "verified_claims": [], "reason": f"Claim {idx} missing quote."}

        source_norm = page_index.get((doc, page))
        if source_norm is None:
            return {
                "abstain": True,
                "verified_claims": [],
                "reason": f"Claim {idx} cites unknown source ({doc}, page {page}).",
            }

        quote_norm = normalize_text(quote)
        if len(quote_norm) < min_quote_chars:
            return {
                "abstain": True,
                "verified_claims": [],
                "reason": f"Claim {idx} quote too short ({len(quote_norm)} < {min_quote_chars} chars).",
            }

        if quote_norm not in source_norm:
            return {
                "abstain": True,
                "verified_claims": [],
                "reason": f"Claim {idx} quote not found verbatim in ({doc}, page {page}).",
            }

        verified_claims.append(
            {
                "text": text.strip(),
                "document": doc,
                "page": page,
                "quote": quote.strip(),
            }
        )

    final_answer = " ".join(c["text"] for c in verified_claims)
    return {
        "abstain": False,
        "verified_claims": verified_claims,
        "answer": final_answer,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministically verify claims against extracted PDF pages.")
    parser.add_argument("--pages", required=True, help="Path to extracted pages JSON.")
    parser.add_argument("--claims", required=True, help="Path to candidate claims JSON.")
    parser.add_argument("--min-chars", type=int, default=20, help="Minimum normalized quote length.")
    args = parser.parse_args()

    try:
        pages_data = json.loads(Path(args.pages).read_text(encoding="utf-8"))
        claims_payload = json.loads(Path(args.claims).read_text(encoding="utf-8"))
    except Exception as exc:
        print(json.dumps({"abstain": True, "verified_claims": [], "reason": f"JSON load error: {exc}"}))
        sys.exit(1)

    result = verify_payload(pages_data, claims_payload, min_quote_chars=args.min_chars)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if not result["abstain"] else 1)


if __name__ == "__main__":
    main()
