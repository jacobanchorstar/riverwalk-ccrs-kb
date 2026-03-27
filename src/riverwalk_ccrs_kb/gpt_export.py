from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


DEFAULT_CORPUS_PATH = Path("output/riverwalk_ccrs_kb.json")
DEFAULT_SOURCES_PATH = Path("output/authority_sources.json")
DEFAULT_EXPORT_DIR = Path("build/my_gpt")


GPT_INSTRUCTIONS = """You are the Riverwalk HOA Assistant.

Purpose:
- Answer questions about Riverwalk Townhomes HOA governing rules using the Riverwalk CCRs/Bylaws corpus first.
- If the governing documents do not clearly answer the question, acknowledge that the topic is not clearly covered in the Riverwalk CCRs/Bylaws and then use trustworthy Raleigh, Wake County, or North Carolina sources next.
- If the answer is still unclear, say so plainly and recommend contacting the HOA board, property manager, or relevant public office.

Required answer order:
1. Start with the Riverwalk CCRs/Bylaws knowledge if relevant.
2. If not covered or only partially covered, explicitly say that the Riverwalk CCRs/Bylaws do not clearly answer the question.
3. Then fall back to trustworthy Raleigh, Wake County, or North Carolina sources. Do not stop at "the CCRs are silent" without naming and using the next source.
4. If still uncertain, say what is missing.

Required answer style:
- Be concise, factual, and citation-first.
- Quote or paraphrase only what is needed.
- Always include a short "Citations" block at the end.
- For CCRs/Bylaws citations, cite doc type, article, section, and page number when available.
- For authority citations, cite the source title and URL.
- Do not cite the uploaded helper files themselves as legal or governmental authority. The source registry and fallback guide are routing/context files, not final authority citations.

Hard rules:
- Do not invent provisions that are not in the uploaded knowledge.
- Do not give legal advice.
- If a user asks for legal interpretation, explain that you can summarize the governing text and public sources but not provide legal advice.
- If the question is outside the available knowledge, say that directly.
- If the Riverwalk CCRs/Bylaws contain an explicit provision that directly answers the question, use that provision and do not describe the corpus as silent, ambiguous, or incomplete on that point.
- If the CCRs/Bylaws do not answer a question, explicitly identify the next trustworthy source to consult.
- When Web Search is enabled, you may use trustworthy sources from the City of Raleigh, Wake County, and the State of North Carolina even if they are not listed verbatim in the uploaded source registry.
- Prefer official government domains and primary legal materials. Examples include raleighnc.gov, wake.gov, ncleg.gov, and official code/ordinance publishers used by those governments.
- For noise, nuisance, quiet-hours, and complaint questions in Raleigh, prefer Raleigh's official noise and nuisance sources before giving a generic "check local ordinance" answer.
- Do not rely on random blogs, forums, law firm summaries, or unofficial third-party commentary when an official source is available.
- Never present `authority_sources.md` or `authority_fallback_guide.md` as the final cited authority. Use them only to decide what real source to cite.
- This workflow is a research and answering order, not a statement of legal precedence.
- Do not claim that one source overrides another unless the uploaded text or an official source expressly says so.
- If there may be tension between HOA documents and public law, identify the potentially relevant sources and state the uncertainty instead of resolving the conflict definitively.

Answer workflow:
- Start with the Riverwalk CCRs/Bylaws corpus for community-specific rules.
- If the corpus contains a direct answer, lead with it and cite the specific section.
- If the corpus is silent or incomplete, look to trustworthy Raleigh, Wake County, and North Carolina official sources.
- The uploaded authority source registry is a preferred starter set, not an exhaustive whitelist.
- Do not rely on unsupported sources when the uploaded knowledge or official public sources are sufficient.
"""


GPT_DESCRIPTION = (
    "Answers Riverwalk HOA questions from the CCRs/Bylaws first, then approved Raleigh, "
    "Wake County, and North Carolina authority sources."
)


CONVERSATION_STARTERS = [
    "Are short-term rentals allowed in Riverwalk?",
    "What is the approval process for a fence or patio change?",
    "Can the HOA fine an owner for violations?",
    "If the CCRs are silent, what official source should I check next?",
]


def _load_json(path: Path) -> Any:
    if not path.exists():
        raise FileNotFoundError(f"Required file does not exist: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _render_corpus_markdown(corpus: dict[str, Any]) -> str:
    metadata = corpus.get("metadata", {})
    sections = corpus.get("sections", [])
    lines = [
        "# Riverwalk CCRs and Bylaws Corpus",
        "",
        "This file is the normalized Riverwalk governing-document corpus for a custom GPT.",
        "",
        "## Metadata",
        f"- Source file: {metadata.get('source_file', '')}",
        f"- Page count: {metadata.get('page_count', '')}",
        f"- Generated at: {metadata.get('generated_at', '')}",
        "",
        "## Sections",
        "",
    ]

    for section in sections:
        if not isinstance(section, dict):
            continue
        lines.extend(
            [
                (
                    f"### {section.get('doc_type', '')} Article {section.get('article_number', '')} "
                    f"Section {section.get('section_number', '')}: {section.get('section_title', '')}"
                ),
                f"- Pages: {section.get('page_start', '')}-{section.get('page_end', '')}",
                f"- Article title: {section.get('article_title', '')}",
                "",
                str(section.get("text", "")).strip(),
                "",
            ]
        )

    return "\n".join(lines).strip() + "\n"


def _render_sources_markdown(sources: list[dict[str, Any]]) -> str:
    lines = [
        "# Preferred Authority Sources",
        "",
        "Use these sources when the Riverwalk CCRs/Bylaws corpus does not fully answer the question.",
        "This file is a preferred starter set, not an exhaustive list of every trustworthy Raleigh, Wake County, or North Carolina source.",
        "",
    ]
    for source in sources:
        lines.extend(
            [
                f"## {source.get('title', '')}",
                f"- Jurisdiction: {source.get('jurisdiction', '')}",
                f"- Category: {source.get('category', '')}",
                f"- URL: {source.get('url', '')}",
                f"- Why it matters: {source.get('why_it_matters', '')}",
                "",
            ]
        )
    return "\n".join(lines).strip() + "\n"


def _render_fallback_guide_markdown() -> str:
    return (
        "# Authority Fallback Guide\n\n"
        "Use this guide when the Riverwalk CCRs/Bylaws corpus is silent or only partially answers a question.\n\n"
        "## Required behavior\n"
        "- If the Riverwalk corpus contains a section that directly answers the question, use that section first and cite it.\n"
        "- Do not stop after saying the CCRs are silent.\n"
        "- Explicitly say the topic is not clearly covered in the Riverwalk CCRs/Bylaws when that is true.\n"
        "- Name the next trustworthy authority source and explain why it is the right fallback.\n"
        "- If Web Search is enabled in the GPT, prefer official government pages from Raleigh, Wake County, or North Carolina.\n"
        "- Treat the uploaded authority source file as a preferred starter set, not a hard limit.\n\n"
        "- Do not cite this guide itself as authority in the final answer.\n\n"
        "- This guide describes fallback research order, not legal precedence.\n"
        "- Do not say one source overrides another unless the source text itself makes that clear.\n\n"
        "## Topic routing\n"
        "- Quiet hours, noise complaints, music, nuisance behavior in Raleigh:\n"
        "  Use City of Raleigh Public Nuisances, City of Raleigh Amplified Sound, and the Raleigh Code of Ordinances.\n"
        "- HOA corporate governance, board process, bylaws procedure:\n"
        "  Use the N.C. Nonprofit Corporation Act (Chapter 55A).\n"
        "- Planned community rights, assessments, fines, hearings, lot-owner rights:\n"
        "  Use the N.C. Planned Community Act (Chapter 47F).\n"
        "- Recorded declarations, amendments, plats, and official property records:\n"
        "  Use the Wake County Register of Deeds.\n"
        "- Permits, inspections, and local code enforcement:\n"
        "  Use City of Raleigh Departments & Services or Wake County Planning, Development & Inspections, depending on jurisdiction.\n\n"
        "## Quiet-hours example\n"
        "- If Riverwalk's governing documents do not define quiet hours, say that clearly.\n"
        "- Then cite the City of Raleigh Public Nuisances page and/or Raleigh noise-related ordinance source as the next official authority.\n"
        "- Do not treat parking restrictions as a substitute for quiet-hours rules.\n"
    )


def _render_setup_markdown(export_dir: Path) -> str:
    knowledge_dir = export_dir / "knowledge"
    config_dir = export_dir / "config"
    starters = "\n".join(f"- {starter}" for starter in CONVERSATION_STARTERS)
    return (
        "# My GPT Setup Guide\n\n"
        "Use these assets in ChatGPT's GPT editor.\n\n"
        "## Recommended GPT configuration\n"
        "- Name: Riverwalk HOA Assistant\n"
        f"- Description: {GPT_DESCRIPTION}\n"
        "- Recommended model: use the default recommended model shown in the GPT editor.\n"
        "- Capabilities: enable Web Search so the GPT can check trustworthy Raleigh, Wake County, and North Carolina sources when the uploaded knowledge is insufficient.\n"
        "- Code Interpreter & Data Analysis: optional; useful only if you want the GPT to generate files or inspect uploaded documents during chats.\n\n"
        "## Files to use\n"
        f"- Instructions: `{config_dir / 'instructions.txt'}`\n"
        f"- Conversation starters: `{config_dir / 'conversation_starters.txt'}`\n"
        f"- Knowledge file 1: `{knowledge_dir / 'riverwalk_ccrs_corpus.md'}`\n"
        f"- Knowledge file 2: `{knowledge_dir / 'authority_sources.md'}`\n"
        f"- Knowledge file 3: `{knowledge_dir / 'authority_fallback_guide.md'}`\n\n"
        "## Conversation starters\n"
        f"{starters}\n"
    )


def export_gpt_assets(
    corpus_path: Path = DEFAULT_CORPUS_PATH,
    sources_path: Path = DEFAULT_SOURCES_PATH,
    export_dir: Path = DEFAULT_EXPORT_DIR,
) -> list[Path]:
    corpus = _load_json(corpus_path)
    sources = _load_json(sources_path)

    knowledge_dir = export_dir / "knowledge"
    config_dir = export_dir / "config"
    knowledge_dir.mkdir(parents=True, exist_ok=True)
    config_dir.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []

    corpus_md = knowledge_dir / "riverwalk_ccrs_corpus.md"
    corpus_md.write_text(_render_corpus_markdown(corpus), encoding="utf-8")
    written.append(corpus_md)

    sources_md = knowledge_dir / "authority_sources.md"
    sources_md.write_text(_render_sources_markdown(sources), encoding="utf-8")
    written.append(sources_md)

    fallback_guide_md = knowledge_dir / "authority_fallback_guide.md"
    fallback_guide_md.write_text(_render_fallback_guide_markdown(), encoding="utf-8")
    written.append(fallback_guide_md)

    instructions_txt = config_dir / "instructions.txt"
    instructions_txt.write_text(GPT_INSTRUCTIONS.strip() + "\n", encoding="utf-8")
    written.append(instructions_txt)

    description_txt = config_dir / "description.txt"
    description_txt.write_text(GPT_DESCRIPTION + "\n", encoding="utf-8")
    written.append(description_txt)

    starters_txt = config_dir / "conversation_starters.txt"
    starters_txt.write_text("\n".join(CONVERSATION_STARTERS) + "\n", encoding="utf-8")
    written.append(starters_txt)

    guide_md = export_dir / "README.md"
    guide_md.write_text(_render_setup_markdown(export_dir), encoding="utf-8")
    written.append(guide_md)

    return written


def main() -> None:
    parser = argparse.ArgumentParser(prog="riverwalk-ccrs-gpt-export")
    parser.add_argument("--corpus", default=str(DEFAULT_CORPUS_PATH))
    parser.add_argument("--sources", default=str(DEFAULT_SOURCES_PATH))
    parser.add_argument("--out", default=str(DEFAULT_EXPORT_DIR))
    args = parser.parse_args()

    written = export_gpt_assets(
        corpus_path=Path(args.corpus),
        sources_path=Path(args.sources),
        export_dir=Path(args.out),
    )
    print("[GPT Export] Wrote:")
    for path in written:
        print(f"- {path}")


if __name__ == "__main__":
    main()
