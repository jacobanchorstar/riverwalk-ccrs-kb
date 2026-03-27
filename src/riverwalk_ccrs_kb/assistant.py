from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from openai import OpenAI
except Exception:  # pragma: no cover - fallback when dependency is unavailable
    OpenAI = None  # type: ignore[assignment]

try:
    from dotenv import find_dotenv, load_dotenv
except Exception:  # pragma: no cover - fallback when dependency is unavailable
    find_dotenv = None  # type: ignore[assignment]
    load_dotenv = None  # type: ignore[assignment]


WORD_RE = re.compile(r"[a-z0-9]+")
DEFAULT_MODEL = "gpt-5-mini"


def _load_env_files() -> None:
    # Prefer a .env in the current working tree.
    if find_dotenv is not None and load_dotenv is not None:
        env_path = find_dotenv(filename=".env", usecwd=True)
        if env_path:
            load_dotenv(env_path, override=False)
            return

    # Fallback parser when python-dotenv is unavailable.
    env_file = Path(".env")
    if not env_file.exists():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True)
class AnswerResult:
    answer: str
    used_openai: bool
    citations: list[dict[str, Any]]


class RiverwalkAssistant:
    def __init__(
        self,
        corpus_path: Path = Path("output/riverwalk_ccrs_kb.json"),
        authority_sources_path: Path = Path("output/authority_sources.json"),
        model: str = DEFAULT_MODEL,
    ) -> None:
        _load_env_files()
        self.corpus_path = corpus_path
        self.authority_sources_path = authority_sources_path
        self.model = os.getenv("OPENAI_MODEL", model)

        self.corpus = self._load_json(corpus_path)
        self.sections = self.corpus.get("sections", [])
        self.authority_sources = self._load_json(authority_sources_path, default=[])

    @staticmethod
    def _load_json(path: Path, default: Any | None = None) -> Any:
        if not path.exists():
            if default is not None:
                return default
            raise FileNotFoundError(f"Required file does not exist: {path}")
        return json.loads(path.read_text(encoding="utf-8"))

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        return {w for w in WORD_RE.findall(text.lower()) if len(w) > 2}

    def retrieve_sections(self, question: str, limit: int = 6) -> list[dict[str, Any]]:
        q_tokens = self._tokenize(question)
        if not q_tokens:
            return []

        scored: list[tuple[int, dict[str, Any]]] = []
        for section in self.sections:
            if not isinstance(section, dict):
                continue
            raw = " ".join(
                [
                    str(section.get("article_title", "")),
                    str(section.get("section_title", "")),
                    str(section.get("text", "")),
                ]
            )
            s_tokens = self._tokenize(raw)
            score = len(q_tokens.intersection(s_tokens))
            if score > 0:
                scored.append((score, section))

        scored.sort(
            key=lambda x: (
                x[0],
                int(x[1].get("page_end", 0)),
            ),
            reverse=True,
        )
        return [s for _, s in scored[:limit]]

    @staticmethod
    def _format_corpus_citations(sections: list[dict[str, Any]]) -> list[dict[str, Any]]:
        citations: list[dict[str, Any]] = []
        for s in sections:
            citations.append(
                {
                    "type": "ccrs_bylaws",
                    "doc_type": s.get("doc_type"),
                    "article_number": s.get("article_number"),
                    "section_number": s.get("section_number"),
                    "section_title": s.get("section_title"),
                    "page_start": s.get("page_start"),
                    "page_end": s.get("page_end"),
                }
            )
        return citations

    @staticmethod
    def _format_corpus_context(sections: list[dict[str, Any]]) -> str:
        if not sections:
            return "No relevant Riverwalk CCRs/Bylaws sections found."
        blocks: list[str] = []
        for s in sections:
            blocks.append(
                (
                    f"- {s.get('doc_type')} Article {s.get('article_number')} "
                    f"Section {s.get('section_number')} ({s.get('section_title')}) "
                    f"[pages {s.get('page_start')}-{s.get('page_end')}]:\n"
                    f"{s.get('text', '')}"
                )
            )
        return "\n\n".join(blocks)

    @staticmethod
    def _format_authority_context(authority_sources: list[dict[str, Any]], limit: int = 6) -> str:
        if not authority_sources:
            return "No authority sources available."
        lines: list[str] = []
        for src in authority_sources[:limit]:
            lines.append(
                (
                    f"- {src.get('title')} ({src.get('jurisdiction')} / {src.get('category')}): "
                    f"{src.get('url')} | Why: {src.get('why_it_matters')}"
                )
            )
        return "\n".join(lines)

    def _fallback_answer(self, question: str, sections: list[dict[str, Any]]) -> str:
        if not sections:
            return (
                "I could not find a direct match in the Riverwalk CCRs/Bylaws corpus. "
                "Please check an approved authority in authority_sources.json and verify with the HOA board or "
                "property manager. This is not legal advice."
            )
        lead = sections[0]
        return (
            "This is a local fallback response (OpenAI not configured). "
            f"The most relevant section appears to be {lead.get('doc_type')} Article {lead.get('article_number')} "
            f"Section {lead.get('section_number')} on pages {lead.get('page_start')}-{lead.get('page_end')}. "
            "For a full grounded answer, set OPENAI_API_KEY and ask again."
        )

    def answer(self, question: str) -> AnswerResult:
        sections = self.retrieve_sections(question)
        citations = self._format_corpus_citations(sections)

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key or OpenAI is None:
            return AnswerResult(
                answer=self._fallback_answer(question, sections),
                used_openai=False,
                citations=citations,
            )

        client = OpenAI(api_key=api_key)
        system_prompt = (
            "You are a Riverwalk HOA assistant. Follow this strict order:\n"
            "1) Answer from Riverwalk CCRs/Bylaws context first and cite section/page.\n"
            "2) If not covered, cite an approved authority source.\n"
            "3) If still unclear, say uncertain and recommend contacting HOA board/property manager or public office.\n"
            "4) Never provide legal advice.\n"
            "Keep the answer concise, factual, and citation-first."
        )

        user_context = (
            f"Question:\n{question}\n\n"
            f"Riverwalk CCRs/Bylaws context:\n{self._format_corpus_context(sections)}\n\n"
            f"Approved authority source registry:\n{self._format_authority_context(self.authority_sources)}\n\n"
            "Return a concise answer with a short 'Citations' block."
        )

        try:
            resp = client.responses.create(
                model=self.model,
                input=[
                    {"role": "system", "content": [{"type": "input_text", "text": system_prompt}]},
                    {"role": "user", "content": [{"type": "input_text", "text": user_context}]},
                ],
            )
            text = getattr(resp, "output_text", "").strip()
            if not text:
                text = self._fallback_answer(question, sections)
                used_openai = False
            else:
                used_openai = True
        except Exception as exc:  # pragma: no cover - network/runtime dependent
            text = (
                f"{self._fallback_answer(question, sections)} "
                f"(OpenAI call failed: {exc})"
            )
            used_openai = False

        return AnswerResult(answer=text, used_openai=used_openai, citations=citations)
