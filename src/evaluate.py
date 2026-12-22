"""
Evaluation layer for the Ask the UK Rulebook RAG system.

This is not a mock. It runs the real retrieval-and-answer pipeline over a
hand-written gold set and measures whether the system is actually trustworthy:

  1. Groundedness  - is the answer's wording supported by the retrieved passages
                     (a proxy for "did it stick to the sources and not invent things").
  2. Citation rate - when it answers, does it cite its sources.
  3. Refusal skill - does it correctly say "not covered" for questions whose
                     answer is genuinely absent from the corpus. We score this as
                     a classification problem (precision, recall, F1) because a
                     system that never refuses looks great on accuracy alone but
                     is quietly dangerous.
  4. Keyword cover - for answerable questions, do the expected key facts appear.

Outputs:
  eval/report.json  - full machine-readable detail, one record per question.
  eval/report.html  - a styled dashboard a reviewer can open in a browser.
"""

import json
import re
import time
from datetime import datetime
from pathlib import Path

GOLD_FILE = Path("eval/gold.jsonl")
JSON_OUT = Path("eval/report.json")
HTML_OUT = Path("eval/report.html")
REFUSAL_TEXT = "not covered in the provided guidance"


def load_gold():
    items = []
    with GOLD_FILE.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def has_citation(answer):
    """True if the answer contains a bracketed number like [1] or [1, 2]."""
    return bool(re.search(r"\[\d+", answer))


def is_refusal(answer):
    return REFUSAL_TEXT in answer.lower()


def groundedness_score(answer, sources):
    """
    Fraction of the answer's content words that also appear in the retrieved
    passages. High overlap means the answer is drawn from the sources rather
    than invented. Simple, transparent, and honest about being a proxy.
    """
    stop = {
        "the", "a", "an", "and", "or", "of", "to", "in", "for", "on", "is",
        "are", "you", "your", "this", "that", "with", "can", "may", "it",
        "as", "be", "by", "if", "we", "our", "have", "has", "must", "should",
    }
    source_text = " ".join(s["text"] for s in sources).lower()
    source_words = set(re.findall(r"[a-z]+", source_text))

    answer_words = [w for w in re.findall(r"[a-z]+", answer.lower()) if w not in stop]
    if not answer_words:
        return 0.0

    matched = sum(1 for w in answer_words if w in source_words)
    return matched / len(answer_words)


def evaluate_one(item):
    # Imported here so the scoring helpers can be tested without loading the
    # embedding model, the vector store or the Gemini client.
    from src.rag import answer_question

    output = answer_question(item["question"])
    answer = output["answer"]
    sources = output["sources"]

    should_refuse = item["expected"] == "not_covered"
    refused = is_refusal(answer)

    record = {
        "id": item["id"],
        "question": item["question"],
        "expected": item["expected"],
        "refused": refused,
        "refusal_correct": refused == should_refuse,
        "has_citation": None if should_refuse else has_citation(answer),
        "groundedness": None if refused else round(groundedness_score(answer, sources), 3),
        "keyword_coverage": None,
        "answer": answer,
    }

    if not should_refuse and item.get("keywords"):
        low = answer.lower()
        hits = [k for k in item["keywords"] if k.lower() in low]
        record["keyword_coverage"] = round(len(hits) / len(item["keywords"]), 3)

    return record


def confusion(results):
    """
    Treat "correctly refuses an unanswerable question" as the positive class.
    tp: should refuse and did.  fp: should NOT refuse but did (over-cautious).
    fn: should refuse but didn't (a hallucination risk).  tn: answered correctly.
    """
    tp = fp = fn = tn = 0
    for r in results:
        should_refuse = r["expected"] == "not_covered"
        if should_refuse and r["refused"]:
            tp += 1
        elif not should_refuse and r["refused"]:
            fp += 1
        elif should_refuse and not r["refused"]:
            fn += 1
        else:
            tn += 1
    return tp, fp, fn, tn


def safe_div(a, b):
    return a / b if b else 0.0


def summarise(results):
    total = len(results)
    tp, fp, fn, tn = confusion(results)

    precision = safe_div(tp, tp + fp)
    recall = safe_div(tp, tp + fn)
    f1 = safe_div(2 * precision * recall, precision + recall)

    answerable = [r for r in results if r["expected"] == "answerable"]
    cited = sum(1 for r in answerable if r["has_citation"])
    grounded = [r["groundedness"] for r in answerable if r["groundedness"] is not None]
    keyword = [r["keyword_coverage"] for r in answerable if r["keyword_coverage"] is not None]

    summary = {
        "generated_at": datetime.now().strftime("%d %b %Y, %H:%M"),
        "total_questions": total,
        "answerable": len(answerable),
        "unanswerable": total - len(answerable),
        "refusal_accuracy": round(safe_div(tp + tn, total), 3),
        "refusal_precision": round(precision, 3),
        "refusal_recall": round(recall, 3),
        "refusal_f1": round(f1, 3),
        "citation_rate": round(safe_div(cited, len(answerable)), 3),
        "mean_groundedness": round(safe_div(sum(grounded), len(grounded)), 3),
        "mean_keyword_coverage": round(safe_div(sum(keyword), len(keyword)), 3),
        "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
    }
    return summary


def print_summary(s):
    print("\n=== Ask the UK Rulebook - Evaluation report ===")
    print(f"Generated:            {s['generated_at']}")
    print(f"Questions:            {s['total_questions']} "
          f"({s['answerable']} answerable, {s['unanswerable']} unanswerable)")
    print("-" * 48)
    print(f"Refusal accuracy:     {s['refusal_accuracy']:.0%}")
    print(f"Refusal precision:    {s['refusal_precision']:.0%}")
    print(f"Refusal recall:       {s['refusal_recall']:.0%}  "
          f"(caught {s['confusion']['tp']}/{s['confusion']['tp'] + s['confusion']['fn']} unanswerable)")
    print(f"Refusal F1:           {s['refusal_f1']:.2f}")
    print(f"Citation rate:        {s['citation_rate']:.0%}")
    print(f"Mean groundedness:    {s['mean_groundedness']:.2f}")
    print(f"Mean keyword cover:   {s['mean_keyword_coverage']:.2f}")
    print("=" * 48)


def write_html(summary, results):
    def metric_card(label, value, note):
        return f"""
        <div class="card">
          <div class="metric">{value}</div>
          <div class="label">{label}</div>
          <div class="note">{note}</div>
        </div>"""

    cards = "".join([
        metric_card("Refusal F1", f"{summary['refusal_f1']:.2f}",
                    "correctly declines when the answer is absent"),
        metric_card("Citation rate", f"{summary['citation_rate']:.0%}",
                    "answers that cite their sources"),
        metric_card("Groundedness", f"{summary['mean_groundedness']:.2f}",
                    "answer wording backed by retrieved text"),
        metric_card("Keyword cover", f"{summary['mean_keyword_coverage']:.0%}",
                    "expected facts present in answers"),
    ])

    rows = ""
    for r in results:
        ok = "pass" if r["refusal_correct"] else "fail"
        badge = "correct" if r["refusal_correct"] else "wrong"
        ground = "-" if r["groundedness"] is None else f"{r['groundedness']:.2f}"
        cite = "-" if r["has_citation"] is None else ("yes" if r["has_citation"] else "no")
        kw = "-" if r["keyword_coverage"] is None else f"{r['keyword_coverage']:.0%}"
        expected = "answerable" if r["expected"] == "answerable" else "not covered"
        acted = "refused" if r["refused"] else "answered"
        rows += f"""
        <tr class="{ok}">
          <td class="q">{r['question']}</td>
          <td>{expected}</td>
          <td>{acted}</td>
          <td><span class="badge {ok}">{badge}</span></td>
          <td class="num">{ground}</td>
          <td class="num">{cite}</td>
          <td class="num">{kw}</td>
        </tr>"""

    cm = summary["confusion"]
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ask the UK Rulebook - Evaluation report</title>
<style>
  :root {{
    --bg: #0f1117; --panel: #171a23; --line: #262b38;
    --text: #e7eaf0; --muted: #9aa3b5; --accent: #6c7bff;
    --pass: #37d67a; --fail: #ff5c73;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; background: var(--bg); color: var(--text);
    font-family: -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif;
    line-height: 1.5;
  }}
  .wrap {{ max-width: 1000px; margin: 0 auto; padding: 48px 24px 80px; }}
  h1 {{ font-size: 28px; margin: 0 0 4px; letter-spacing: -0.3px; }}
  .sub {{ color: var(--muted); margin: 0 0 32px; font-size: 14px; }}
  .cards {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 40px; }}
  .card {{
    background: var(--panel); border: 1px solid var(--line);
    border-radius: 14px; padding: 20px;
  }}
  .metric {{ font-size: 34px; font-weight: 700; color: var(--accent); letter-spacing: -1px; }}
  .label {{ font-size: 13px; font-weight: 600; margin-top: 6px; }}
  .note {{ font-size: 11.5px; color: var(--muted); margin-top: 4px; }}
  h2 {{ font-size: 16px; margin: 36px 0 12px; }}
  .conf {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 8px; }}
  .conf div {{ background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 14px; text-align: center; }}
  .conf b {{ display: block; font-size: 22px; }}
  .conf span {{ font-size: 11px; color: var(--muted); }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 13px; }}
  th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--line); }}
  th {{ color: var(--muted); font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: 0.4px; }}
  td.q {{ max-width: 320px; }}
  td.num {{ text-align: center; color: var(--muted); }}
  .badge {{ padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; }}
  .badge.pass {{ background: rgba(55,214,122,0.15); color: var(--pass); }}
  .badge.fail {{ background: rgba(255,92,115,0.15); color: var(--fail); }}
  .footnote {{ color: var(--muted); font-size: 12px; margin-top: 28px; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Ask the UK Rulebook &mdash; Evaluation report</h1>
  <p class="sub">Real evaluation of the RAG pipeline over a curated gold set &middot; generated {summary['generated_at']}
     &middot; {summary['total_questions']} questions ({summary['answerable']} answerable, {summary['unanswerable']} unanswerable)</p>

  <div class="cards">{cards}</div>

  <h2>Refusal decision &mdash; can it tell what it doesn't know?</h2>
  <p class="sub" style="margin-bottom:14px">Positive class = correctly refusing an unanswerable question.
     Precision {summary['refusal_precision']:.0%} &middot; Recall {summary['refusal_recall']:.0%} &middot; F1 {summary['refusal_f1']:.2f}</p>
  <div class="conf">
    <div><b style="color:var(--pass)">{cm['tp']}</b><span>correctly refused</span></div>
    <div><b style="color:var(--pass)">{cm['tn']}</b><span>correctly answered</span></div>
    <div><b style="color:var(--fail)">{cm['fn']}</b><span>missed refusal (risk)</span></div>
    <div><b>{cm['fp']}</b><span>over-cautious</span></div>
  </div>

  <h2>Per-question results</h2>
  <table>
    <thead><tr>
      <th>Question</th><th>Expected</th><th>Acted</th><th>Refusal</th>
      <th>Ground</th><th>Cited</th><th>Keywords</th>
    </tr></thead>
    <tbody>{rows}</tbody>
  </table>

  <p class="footnote">Groundedness is a lexical-overlap proxy for whether the answer is supported by retrieved text,
     not a semantic entailment score &mdash; labelled honestly as an approximation.
     Corpus: a bounded public slice of GOV.UK data-protection guidance.</p>
</div>
</body>
</html>"""
    HTML_OUT.write_text(html, encoding="utf-8")


def run_evaluation():
    gold = load_gold()
    print(f"Running evaluation over {len(gold)} gold questions...\n")

    results = []
    for i, item in enumerate(gold, start=1):
        print(f"  [{i}/{len(gold)}] {item['question'][:55]}")
        results.append(evaluate_one(item))
        time.sleep(1)  # gentle pacing for the free API tier

    summary = summarise(results)

    JSON_OUT.write_text(json.dumps({"summary": summary, "results": results}, indent=2), encoding="utf-8")
    write_html(summary, results)

    print_summary(summary)
    print(f"\nSaved: {JSON_OUT}")
    print(f"Saved: {HTML_OUT}  (open this in a browser)")
    return summary, results


if __name__ == "__main__":
    run_evaluation()