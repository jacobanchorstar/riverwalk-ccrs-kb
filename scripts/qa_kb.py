from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any


SUSPICIOUS_TOKEN_RE = re.compile(
    r"(?:\b(?:ltem|Articie|Sectlon|BYIaws)\b)|(?:\|{2,})|(?:[_~`]{3,})|(?:[A-Za-z0-9]{30,})",
    re.IGNORECASE,
)
REPLACEMENT_CHAR_RE = re.compile("\ufffd")


@dataclass
class Finding:
    code: str
    section_idx: int
    section_number: str
    page_start: int | None
    page_end: int | None
    detail: str


def _safe_int(v: Any) -> int | None:
    return v if isinstance(v, int) else None


def scan_corpus(
    corpus_path: Path,
    min_text_chars: int = 80,
    min_title_chars: int = 3,
    check_end_punct: bool = False,
) -> list[Finding]:
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    sections = corpus.get("sections", [])
    findings: list[Finding] = []

    for idx, s in enumerate(sections):
        if not isinstance(s, dict):
            findings.append(
                Finding(
                    code="SECTION_NOT_OBJECT",
                    section_idx=idx,
                    section_number="?",
                    page_start=None,
                    page_end=None,
                    detail="Section is not a JSON object.",
                )
            )
            continue

        section_number = str(s.get("section_number", "?"))
        section_title = str(s.get("section_title", "")).strip()
        text = str(s.get("text", "")).strip()
        title_lower = section_title.lower()
        page_start = _safe_int(s.get("page_start"))
        page_end = _safe_int(s.get("page_end"))

        if len(section_title) < min_title_chars:
            findings.append(
                Finding(
                    code="MISSING_OR_SHORT_TITLE",
                    section_idx=idx,
                    section_number=section_number,
                    page_start=page_start,
                    page_end=page_end,
                    detail=f"section_title too short ({len(section_title)} chars).",
                )
            )

        if len(text) < min_text_chars and "intentionally omitted" not in title_lower:
            findings.append(
                Finding(
                    code="VERY_SHORT_TEXT",
                    section_idx=idx,
                    section_number=section_number,
                    page_start=page_start,
                    page_end=page_end,
                    detail=f"text is short ({len(text)} chars).",
                )
            )

        if REPLACEMENT_CHAR_RE.search(text):
            findings.append(
                Finding(
                    code="REPLACEMENT_CHAR",
                    section_idx=idx,
                    section_number=section_number,
                    page_start=page_start,
                    page_end=page_end,
                    detail="Contains Unicode replacement char U+FFFD.",
                )
            )

        token_match = SUSPICIOUS_TOKEN_RE.search(f"{section_title} {text}")
        if token_match:
            findings.append(
                Finding(
                    code="SUSPICIOUS_TOKEN",
                    section_idx=idx,
                    section_number=section_number,
                    page_start=page_start,
                    page_end=page_end,
                    detail=f"Matched suspicious token {token_match.group(0)!r}.",
                )
            )

        if check_end_punct and text and not re.search(r"[.!?:;]$", text):
            findings.append(
                Finding(
                    code="NO_END_PUNCT",
                    section_idx=idx,
                    section_number=section_number,
                    page_start=page_start,
                    page_end=page_end,
                    detail="text does not end with sentence punctuation.",
                )
            )

    return findings


def _loc(f: Finding) -> str:
    pages = f"p{f.page_start}-{f.page_end}" if f.page_start and f.page_end else "p?-?"
    return f"section[{f.section_idx}] sec={f.section_number} {pages}"


def main() -> None:
    ap = argparse.ArgumentParser(description="Heuristic QA scan for likely OCR/parser quality issues.")
    ap.add_argument("corpus_json", type=Path, help="Path to the CCRs/Bylaws corpus json (e.g., output/riverwalk_ccrs_kb.json)")
    ap.add_argument("--min-text-chars", type=int, default=80, help="Flag sections with text below this size.")
    ap.add_argument("--min-title-chars", type=int, default=3, help="Flag sections with short/empty titles.")
    ap.add_argument("--limit", type=int, default=150, help="Max findings to print.")
    ap.add_argument(
        "--check-end-punct",
        action="store_true",
        help="Also flag sections whose text does not end with sentence punctuation.",
    )
    ap.add_argument("--fail-on-findings", action="store_true", help="Exit 1 if any findings are produced.")
    args = ap.parse_args()

    findings = scan_corpus(
        args.corpus_json,
        min_text_chars=args.min_text_chars,
        min_title_chars=args.min_title_chars,
        check_end_punct=args.check_end_punct,
    )
    counts = Counter(f.code for f in findings)

    for i, f in enumerate(findings):
        if i >= args.limit:
            break
        print(f"WARN {f.code} {_loc(f)}: {f.detail}")

    if len(findings) > args.limit:
        print(f"... ({len(findings) - args.limit} more findings not shown)")

    print(f"\nSummary: {len(findings)} findings across {len(counts)} checks.")
    if counts:
        detail = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        print(f"By code: {detail}")

    if args.fail_on_findings and findings:
        sys.exit(1)


def scan_kb(
    kb_path: Path,
    min_text_chars: int = 80,
    min_title_chars: int = 3,
    check_end_punct: bool = False,
) -> list[Finding]:
    """Backward-compatible alias for scan_corpus."""
    return scan_corpus(kb_path, min_text_chars, min_title_chars, check_end_punct)


if __name__ == "__main__":
    main()
