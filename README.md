# Riverwalk CCRs Corpus Builder

This project converts the Riverwalk Townhomes HOA governing documents
(CCRs + Bylaws) from an image-based PDF into a structured JSON corpus
that can be searched, analyzed, or used as the primary document layer in
an HOA assistant.

The resulting `output/riverwalk_ccrs_kb.json` file is **not** the full
assistant knowledge base. It is the normalized Riverwalk CCRs/Bylaws
document in JSON form.

In the intended system:
- `riverwalk_ccrs_kb.json` = the Riverwalk governing-document corpus
- `authority_sources.json` = the approved registry of secondary authorities
- the full assistant knowledge base / graph = a downstream layer that combines
  the Riverwalk corpus with retrieved or ingested authoritative sources

The tool performs:
- OCR on the image-based PDF (via Tesseract)
- Article + section detection
- Declaration vs. Bylaws separation
- Cleanup + normalization of text
- JSON output with page references

⚠️ **Important:**  
The Riverwalk CCRs/Bylaws PDF is **not included** in this repository.
You must download your own copy from the Wake County Register of Deeds
and place it locally in:

```
data/Riverwalk_CCRs.pdf
```

---

## 📁 Project Structure

```
src/riverwalk_ccrs_kb/      # Python package: OCR + parsing logic
data/                       # Place Riverwalk_CCRs.pdf here (not committed)
output/                     # JSON output is written here (git-ignored)
pyproject.toml              # Project + dependency configuration
README.md                   # You are reading this
LICENSE                     # MIT License
```

---

## 💻 Where to run this

You can run this project in either place:

- **Your laptop (local)** — best if you want full control and already have Python + Tesseract installed.
- **A cloud dev environment** (Codespaces/remote Linux VM) — good if you do not want to install system dependencies locally.

You do **not** have to use your laptop specifically, but you do need to run the commands in some environment where this repo is checked out and dependencies are installed.

## 🛠 Requirements

### System Dependencies
Install these first (Codespaces or Linux):

```
sudo apt-get update
sudo apt-get install -y tesseract-ocr poppler-utils
```

macOS (Homebrew):

```
brew install tesseract poppler
```

### Python Dependencies

Install using the included pyproject:

```
pip install .
```

---

## 🚀 Usage

1. Put your CCRs PDF in the `data/` folder.

If the folder/file does not exist yet, run:

```bash
mkdir -p data
cp /path/to/your/Riverwalk_CCRs.pdf data/Riverwalk_CCRs.pdf
```

Then verify:

```bash
ls -lh data/Riverwalk_CCRs.pdf
```

Or use the helper script (does the same steps):

```bash
scripts/add_ccrs_pdf.sh /path/to/your/Riverwalk_CCRs.pdf
```

> Tip: The filename is case-sensitive in this project and should be exactly `Riverwalk_CCRs.pdf`.

2. Build the Riverwalk CCRs/Bylaws corpus JSON:

```
riverwalk-ccrs-build
```

3. Output will appear in:

```
output/riverwalk_ccrs_kb.json
```

This file contains structured Articles, Sections, page numbers, and text
extracted from the CCRs/Bylaws PDF. It is the primary Riverwalk document
corpus, not the full assistant knowledge base.

### OCR Cache
- First run performs full OCR and caches page text to `output/riverwalk_ccrs_pages.json`.
- Subsequent runs reuse the cache and skip OCR (much faster). Delete the cache file if you need to force a fresh OCR pass (e.g., after changing Tesseract config or DPI).


### Authority source registry
Export the built-in list of city/county/state sources your assistant should cite when a question is not fully answered by the CCRs/Bylaws text:

```
riverwalk-ccrs-sources
```

This writes:

```
output/authority_sources.json
```

Use this file as the "approved sources" allowlist in your retrieval layer so answers remain grounded in:
- Riverwalk HOA CCRs + Bylaws
- City of Raleigh resources
- Wake County resources
- North Carolina statutes relevant to HOAs

This registry is also not the full assistant knowledge base. It is a source
catalog that your retrieval or ingestion layer should use when expanding
beyond the Riverwalk governing documents.

### Repository scope
This repo currently produces two inputs for a larger assistant system:
- `output/riverwalk_ccrs_kb.json`: the normalized Riverwalk CCRs/Bylaws corpus
- `output/authority_sources.json`: the approved authority/source registry

It now includes a minimal assistant service layer (retrieval + answer API)
that uses those files. The full production knowledge graph and ingestion
pipeline can still be expanded further downstream.

### Assistant service (API + CLI)
Build corpus inputs first:

```bash
riverwalk-ccrs-build
riverwalk-ccrs-sources
```

Optional but recommended for model-backed answers:

```bash
export OPENAI_API_KEY=your_api_key_here
export OPENAI_MODEL=gpt-5-mini
```

You can also place these in a repo-local `.env` file (auto-loaded by the assistant):

```bash
cat > .env <<'EOF'
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-5-mini
EOF
```

Run one-shot terminal question:

```bash
riverwalk-ccrs-assistant-ask "Can I do short-term rentals?"
```

Run API server:

```bash
riverwalk-ccrs-assistant-serve --host 0.0.0.0 --port 8000
```

Ask via HTTP:

```bash
curl -s http://localhost:8000/ask \
  -H 'content-type: application/json' \
  -d '{"question":"Can I do short-term rentals?"}'
```

Notes:
- If `OPENAI_API_KEY` is not set, the assistant returns a deterministic local fallback response with citations.
- `POST /ask` always returns citations from matched Riverwalk sections.

### Docker deployment
Build image:

```bash
docker build -t riverwalk-assistant:latest .
```

Run container:

```bash
docker run --rm -p 8000:8000 \
  -e OPENAI_API_KEY=$OPENAI_API_KEY \
  -v "$(pwd)/output:/app/output" \
  riverwalk-assistant:latest
```

Then call:

```bash
curl http://localhost:8000/health
```

### My GPT export
If you want to build this as a custom GPT in ChatGPT instead of running your
own API service, export GPT Builder-ready assets:

```bash
riverwalk-ccrs-build
riverwalk-ccrs-sources
riverwalk-ccrs-gpt-export
```

This writes:

```text
build/my_gpt/
build/my_gpt/knowledge/riverwalk_ccrs_corpus.md
build/my_gpt/knowledge/authority_sources.md
build/my_gpt/config/instructions.txt
build/my_gpt/config/description.txt
build/my_gpt/config/conversation_starters.txt
build/my_gpt/README.md
```

Then in ChatGPT's GPT editor:
- Create a new GPT.
- Paste `build/my_gpt/config/instructions.txt` into Instructions.
- Paste the description from `build/my_gpt/config/description.txt`.
- Add the conversation starters from `build/my_gpt/config/conversation_starters.txt`.
- Upload all files from `build/my_gpt/knowledge/` as Knowledge.
- Enable Web Search so the GPT can use trustworthy Raleigh, Wake County, and North Carolina sources when the Riverwalk corpus is silent.

OpenAI's help center describes GPT creation and notes that GPTs can include
optional Knowledge files and tools in the GPT editor: https://help.openai.com/en/articles/8555535

### Suggested assistant answer policy
When building your AI assistant, enforce this response order:
1. **CCRs/Bylaws first** (cite article/section/page from `riverwalk_ccrs_kb.json`).
2. **If not covered**, cite one of the official authorities from `authority_sources.json`.
3. **If still unclear**, answer with uncertainty and recommend contacting the HOA board/property manager or the relevant public office.
4. **Never provide legal advice**; present rules and public resources with citations.

### Validation
Run the validator on the generated corpus JSON:

```
riverwalk-ccrs-validate output/riverwalk_ccrs_kb.json
```

Current baseline: `0 errors, 0 warnings` on the latest parser output.
Duplicate definition numbers are disambiguated in output (for example `1.22a` / `1.22b`, `1.37a` / `1.37b`) while preserving the original number in `section_number_original`.

### Heuristic QA scan
Run a quality scan to flag likely OCR/parser misses (short text, empty titles, suspicious tokens):

```bash
python scripts/qa_kb.py output/riverwalk_ccrs_kb.json
```

Optional stricter mode (also flags sections not ending in sentence punctuation):

```bash
python scripts/qa_kb.py output/riverwalk_ccrs_kb.json --check-end-punct
```

### Tests
Run automated tests:

```bash
python -m unittest discover -s tests -v
```

Or use:

```bash
make test
```

### Recommended verification flow
After parser changes, run:

```bash
riverwalk-ccrs-build
riverwalk-ccrs-validate output/riverwalk_ccrs_kb.json
python scripts/qa_kb.py output/riverwalk_ccrs_kb.json
make test
```

### Manual QA helper
`scripts/preview_sections.py` pretty-prints sections to compare with the PDF:

```
python scripts/preview_sections.py output/riverwalk_ccrs_kb.json --pages 4-6 --section 1.
python scripts/preview_sections.py output/riverwalk_ccrs_kb.json --pages 35-37 --section 10.
```

---

## 📄 JSON Output Example

```jsonc
{
  "doc_type": "Declaration",
  "article_number": 10,
  "article_title": "USE RESTRICTIONS",
  "section_number": "10.4",
  "section_title": "Leasing",
  "page_start": 30,
  "page_end": 31,
  "text": "Short-term rentals of less than 180 days are prohibited..."
}
```

---

## 📜 License

This project is released under the MIT License.
See the `LICENSE` file for details.
