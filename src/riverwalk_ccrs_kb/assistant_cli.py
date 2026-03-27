from __future__ import annotations

import argparse
from pathlib import Path

from .assistant import RiverwalkAssistant


def main() -> None:
    parser = argparse.ArgumentParser(prog="riverwalk-ccrs-assistant-ask")
    parser.add_argument("question", help="Question for the Riverwalk HOA assistant.")
    parser.add_argument("--corpus", default="output/riverwalk_ccrs_kb.json")
    parser.add_argument("--sources", default="output/authority_sources.json")
    args = parser.parse_args()

    assistant = RiverwalkAssistant(
        corpus_path=Path(args.corpus),
        authority_sources_path=Path(args.sources),
    )
    result = assistant.answer(args.question)
    print(result.answer)

    if result.citations:
        print("\nCitations:")
        for c in result.citations:
            print(
                f"- {c.get('doc_type')} Article {c.get('article_number')} "
                f"Section {c.get('section_number')} "
                f"(pages {c.get('page_start')}-{c.get('page_end')})"
            )
