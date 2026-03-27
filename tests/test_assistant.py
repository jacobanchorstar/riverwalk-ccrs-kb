from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from riverwalk_ccrs_kb.assistant import RiverwalkAssistant


def _write_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


class TestRiverwalkAssistant(unittest.TestCase):
    def test_retrieve_sections_prefers_relevant_match(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            corpus_path = tmp / "riverwalk_ccrs_kb.json"
            sources_path = tmp / "authority_sources.json"
            _write_json(
                corpus_path,
                {
                    "metadata": {"source_file": "x.pdf", "page_count": 2},
                    "sections": [
                        {
                            "doc_type": "Declaration",
                            "article_number": 10,
                            "section_number": "10.4",
                            "section_title": "Leasing",
                            "page_start": 30,
                            "page_end": 31,
                            "text": "Short-term rentals of less than 180 days are prohibited.",
                        },
                        {
                            "doc_type": "Declaration",
                            "article_number": 3,
                            "section_number": "3.2",
                            "section_title": "Parking",
                            "page_start": 12,
                            "page_end": 13,
                            "text": "No overnight street parking is allowed.",
                        },
                    ],
                },
            )
            _write_json(sources_path, [])

            assistant = RiverwalkAssistant(corpus_path=corpus_path, authority_sources_path=sources_path)
            matches = assistant.retrieve_sections("Are short term rentals allowed?")

        self.assertTrue(matches)
        self.assertEqual(matches[0]["section_number"], "10.4")

    def test_answer_falls_back_without_openai_key(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            corpus_path = tmp / "riverwalk_ccrs_kb.json"
            sources_path = tmp / "authority_sources.json"
            _write_json(
                corpus_path,
                {
                    "metadata": {"source_file": "x.pdf", "page_count": 1},
                    "sections": [
                        {
                            "doc_type": "Bylaws",
                            "article_number": 1,
                            "section_number": "1.1",
                            "section_title": "Name",
                            "page_start": 1,
                            "page_end": 1,
                            "text": "The name of the Association is Riverwalk Townhomes Association.",
                        }
                    ],
                },
            )
            _write_json(sources_path, [])

            old_key = os.environ.pop("OPENAI_API_KEY", None)
            try:
                assistant = RiverwalkAssistant(corpus_path=corpus_path, authority_sources_path=sources_path)
                result = assistant.answer("What is the association name?")
            finally:
                if old_key is not None:
                    os.environ["OPENAI_API_KEY"] = old_key

        self.assertFalse(result.used_openai)
        self.assertIn("fallback", result.answer.lower())
        self.assertTrue(result.citations)


if __name__ == "__main__":
    unittest.main()
