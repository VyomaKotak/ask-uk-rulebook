# Ask the UK Rulebook

A retrieval-augmented question-answering system over UK data-protection guidance.
Ask a plain-English question, and it retrieves the relevant official passages,
answers **with citations to the exact source**, and refuses to answer when the
guidance doesn't cover the question rather than guessing.

The differentiator is an **evaluation layer** that measures whether the answers
are actually grounded, cited, and honestly refused — the part most RAG projects
skip.

---

## Why this exists

Compliance, legal, and product teams lose hours searching long regulatory
documents to answer "are we allowed to do X?". This tool answers such questions
instantly and shows the exact passage behind every answer, so the response is
checkable rather than taken on trust.

---

## What it does

- **Grounded answers.** Every answer is generated only from retrieved GOV.UK
  passages and cites them by number.
- **Honest refusal.** When the corpus doesn't contain the answer, it says
  "not covered in the provided guidance" instead of inventing one.
- **Measured, not claimed.** A real evaluation harness scores the system on a
  curated gold set and produces a dashboard report.

---

## Architecture

```
GOV.UK data-protection guidance
  -> ingestion & chunking (with source + title metadata)   src/ingest.py
  -> embeddings (bge-small sentence-transformer)           src/index.py
  -> vector store (Chroma, local)                          data/chroma
  -> retrieval (top-k relevant passages)                   src/rag.py
  -> LLM generation WITH citations (Gemini, free tier)     src/rag.py
  -> FastAPI endpoint            app/api.py
  -> Streamlit UI                app/ui.py
  -> EVALUATION LAYER            src/evaluate.py
     groundedness, citation accuracy, refusal precision/recall/F1
```

---

## Tech stack

| Layer | Choice |
|-------|--------|
| Framework | LlamaIndex |
| Embeddings | `BAAI/bge-small-en-v1.5` (local, free) |
| Vector store | Chroma (local, persistent) |
| LLM | Google Gemini (`gemini-flash-latest`, free tier) |
| API | FastAPI + Uvicorn |
| UI | Streamlit |
| Evaluation | Custom harness with HTML dashboard |
| Tests | pytest |

The LLM layer is swappable — the retrieval, evaluation, API, and UI don't depend
on which provider generates the final answer.

---

## Evaluation results

Run over a curated gold set of 15 questions (10 answerable from the corpus,
5 deliberately unanswerable). Full detail in `eval/report.html`.

| Metric | Score | What it measures |
|--------|-------|------------------|
| Refusal F1 | 1.00 | correctly declines when the answer is absent |
| Refusal recall | 100% | caught all 5 unanswerable questions |
| Citation rate | 100% | answers that cite their sources |
| Mean groundedness | 0.90 | answer wording backed by retrieved text |
| Keyword coverage | 0.77 | expected key facts present in answers |

**Read these honestly:** the gold set is small and the corpus is a bounded slice,
so these are proof-of-concept numbers, not a claim about production performance.
The value is the harness measuring the right things — especially framing refusal
as a precision/recall problem, because a system that never refuses scores well on
naive accuracy while being unsafe.

---

## Run it

```bash
# 1. set up
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

# 2. add your free Gemini API key to a .env file
#    GOOGLE_API_KEY=your_key_here

# 3. build the corpus and index
python src/ingest.py
python src/index.py

# 4. try a question directly
python src/rag.py

# 5. run the evaluation (produces eval/report.html)
python -m src.evaluate

# 6. run the demo (two terminals)
uvicorn app.api:app --reload    # terminal 1: API
streamlit run app/ui.py         # terminal 2: UI at localhost:8501
```

---

## Tests

```bash
pytest -q
```

---

## Limitations & ethics

- **Decision-support only, not legal advice.** This tool helps find and read
  official guidance; it does not make legal determinations.
- **Bounded, public corpus.** It only ingests a small public slice of GOV.UK
  data-protection guidance. It cannot answer questions outside that slice — and
  correctly refuses when asked.
- **Groundedness is a proxy.** The groundedness metric measures lexical overlap
  between the answer and the retrieved passages, not true semantic entailment.
  A stronger version would use an NLI model or LLM-as-judge; this is labelled as
  an approximation rather than presented as a rigorous score.
- **Small evaluation set.** 15 gold questions demonstrate the harness; production
  use would need a larger set with adversarial "close-but-not-covered" cases.
- **The LLM cites evidence and never makes final decisions.** It is instructed to
  answer only from retrieved passages and to refuse otherwise.
- **Data is public guidance, used politely** — published pages only, with a small
  request delay, not aggressive scraping.

---

## Project structure

```
ask-uk-rulebook/
  src/        ingest.py, index.py, rag.py, evaluate.py
  app/        api.py (FastAPI), ui.py (Streamlit)
  eval/       gold.jsonl, report.json, report.html
  tests/      test_rag.py
  data/       processed chunks + Chroma index (gitignored)
```
