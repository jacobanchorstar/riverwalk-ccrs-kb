from __future__ import annotations

import argparse
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .assistant import RiverwalkAssistant


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)


class AskResponse(BaseModel):
    answer: str
    used_openai: bool
    citations: list[dict]


def create_app(
    corpus_path: Path = Path("output/riverwalk_ccrs_kb.json"),
    authority_sources_path: Path = Path("output/authority_sources.json"),
) -> FastAPI:
    assistant = RiverwalkAssistant(
        corpus_path=corpus_path,
        authority_sources_path=authority_sources_path,
    )

    app = FastAPI(title="Riverwalk HOA Assistant", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/ask", response_model=AskResponse)
    def ask(req: AskRequest) -> AskResponse:
        try:
            result = assistant.answer(req.question)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        return AskResponse(
            answer=result.answer,
            used_openai=result.used_openai,
            citations=result.citations,
        )

    return app


def serve_main() -> None:
    parser = argparse.ArgumentParser(prog="riverwalk-ccrs-assistant-serve")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")
    parser.add_argument("--corpus", default="output/riverwalk_ccrs_kb.json")
    parser.add_argument("--sources", default="output/authority_sources.json")
    args = parser.parse_args()

    app = create_app(Path(args.corpus), Path(args.sources))
    uvicorn.run(app, host=args.host, port=args.port, reload=args.reload)
