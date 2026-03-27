from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from riverwalk_ccrs_kb import cli
from riverwalk_ccrs_kb.parser import build_corpus, write_corpus_to_file


class TestOcrToJson(unittest.TestCase):
    FIXTURES_DIR = Path(__file__).parent / "fixtures"

    def test_builds_expected_corpus_json_from_ocr_page_text(self) -> None:
        # Simulated OCR text for two pages:
        # - page 1 should classify as Declaration
        # - page 2 should classify as Bylaws
        page_texts = [
            "\n".join(
                [
                    "ARTICLE 1: GENERAL PROVISIONS",
                    "1.1 Name: Riverwalk Townhomes Association",
                    "The Association is organized under North Carolina law.",
                ]
            ),
            "\n".join(
                [
                    "ARTICLE 10: MEETINGS",
                    "10.1 Annual Meeting: The annual meeting is held each year.",
                ]
            ),
        ]

        with (
            patch("riverwalk_ccrs_kb.parser.BYLAWS_START_PAGE", 2),
            patch("riverwalk_ccrs_kb.parser.PDF_PATH", Path("data/test_ccrs.pdf")),
        ):
            corpus = build_corpus(page_texts)

            with tempfile.TemporaryDirectory() as td:
                out_path = Path(td) / "corpus.json"
                write_corpus_to_file(corpus, out_path)
                saved = json.loads(out_path.read_text(encoding="utf-8"))

        self.assertIn("metadata", saved)
        self.assertIn("sections", saved)
        self.assertEqual(saved["metadata"]["page_count"], 2)
        self.assertEqual(saved["metadata"]["source_file"], "data/test_ccrs.pdf")
        self.assertEqual(len(saved["sections"]), 2)

        first = saved["sections"][0]
        self.assertEqual(first["doc_type"], "Declaration")
        self.assertEqual(first["article_number"], 1)
        self.assertEqual(first["section_number"], "1.1")
        self.assertEqual(first["section_title"], "Name")
        self.assertEqual(first["page_start"], 1)
        self.assertEqual(first["page_end"], 1)
        self.assertIn("North Carolina law", first["text"])

        second = saved["sections"][1]
        self.assertEqual(second["doc_type"], "Bylaws")
        self.assertEqual(second["article_number"], 10)
        self.assertEqual(second["section_number"], "10.1")
        self.assertEqual(second["section_title"], "Annual Meeting")
        self.assertEqual(second["page_start"], 2)
        self.assertEqual(second["page_end"], 2)
        self.assertIn("annual meeting is held", second["text"].lower())

    def test_duplicate_section_numbers_are_disambiguated(self) -> None:
        page_texts = [
            "\n".join(
                [
                    "ARTICLE 1: DEFINITIONS",
                    "1.20 Limited Common Element: First definition text.",
                    "Additional detail for first definition.",
                ]
            ),
            "\n".join(
                [
                    "ARTICLE 1: DEFINITIONS",
                    "1.20 Limited Common Element: Second definition text.",
                ]
            ),
        ]

        with patch("riverwalk_ccrs_kb.parser.PDF_PATH", Path("data/test_ccrs.pdf")):
            corpus = build_corpus(page_texts)

        sections = corpus["sections"]
        self.assertEqual(len(sections), 2)

        first = sections[0]
        second = sections[1]

        self.assertEqual(first["section_number"], "1.20a")
        self.assertEqual(first["section_number_original"], "1.20")
        self.assertIn("First definition text", first["text"])

        self.assertEqual(second["section_number"], "1.20b")
        self.assertEqual(second["section_number_original"], "1.20")
        self.assertIn("Second definition text", second["text"])

    def test_cli_builds_json_from_cached_ocr_fixture(self) -> None:
        fixture_cache = self.FIXTURES_DIR / "sample_ocr_pages.json"
        self.assertTrue(fixture_cache.exists())

        with tempfile.TemporaryDirectory() as td:
            output_path = Path(td) / "riverwalk_ccrs_kb.json"

            with (
                patch("riverwalk_ccrs_kb.cli.OCR_CACHE_JSON", fixture_cache),
                patch("riverwalk_ccrs_kb.cli.OUTPUT_JSON", output_path),
                patch("riverwalk_ccrs_kb.cli.PDF_PATH", Path("data/test_ccrs.pdf")),
                patch("riverwalk_ccrs_kb.parser.PDF_PATH", Path("data/test_ccrs.pdf")),
                patch("riverwalk_ccrs_kb.parser.BYLAWS_START_PAGE", 2),
                patch("riverwalk_ccrs_kb.cli.ocr_pdf", side_effect=AssertionError("OCR should not run when cache exists")),
            ):
                cli.main()

            saved = json.loads(output_path.read_text(encoding="utf-8"))

        self.assertEqual(saved["metadata"]["source_file"], "data/test_ccrs.pdf")
        self.assertEqual(saved["metadata"]["page_count"], 2)
        self.assertIn("generated_at", saved["metadata"])
        self.assertIn("notes", saved["metadata"])

        sections = saved["sections"]
        self.assertEqual(len(sections), 3)
        self.assertEqual(sections[0]["doc_type"], "Declaration")
        self.assertEqual(sections[0]["section_number"], "1.1")
        self.assertEqual(sections[1]["section_number"], "1.2")
        self.assertEqual(sections[2]["doc_type"], "Bylaws")
        self.assertEqual(sections[2]["section_number"], "10.1")
        self.assertEqual(sections[2]["page_start"], 2)


if __name__ == "__main__":
    unittest.main()
