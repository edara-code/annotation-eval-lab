"""Text annotation: evaluate the Claude autograder against the golden set for NER, intent, and sentiment.

Usage:
    python src/analyze_text_eval.py

Inputs:
    data/text/texts.csv
    annotations/text/golden_labels.json         golden set (Label Studio JSON export)
    annotations/text/autograder_labels.jsonl    Claude labels (one JSON object per line)

Outputs:
    reports/text_eval_summary.md
    reports/text_labels.csv
"""

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from agreement import cohen_kappa, interpret, percent_agreement  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXTS = ROOT / "data" / "text" / "texts.csv"
HUMAN = ROOT / "annotations" / "text" / "golden_labels.json"
JUDGE = ROOT / "annotations" / "text" / "autograder_labels.jsonl"
SUMMARY = ROOT / "reports" / "text_eval_summary.md"
LABELS_CSV = ROOT / "reports" / "text_labels.csv"

ENTITY_TYPES = ["PERSON", "LOCATION", "DATE", "TIME", "DURATION", "DEVICE", "MEDIA"]
EDGE = " .,!?;:'\"“”’"


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def pct(a, b):
    return f"{a / b:.1%}" if b else "n/a"


def clean_span(text, start, end):
    """Trim spaces and punctuation from both ends of a span."""
    while start < end and text[start] in EDGE:
        start += 1
    while end > start and text[end - 1] in EDGE:
        end -= 1
    for suffix in ("'s", "’s"):              # possessive: "Dr. Lee's" counts as "Dr. Lee"
        if text[start:end].endswith(suffix) and end - start > len(suffix):
            end -= len(suffix)
    return start, end


def load_human(texts, path):
    out = {}
    for item in json.loads(path.read_text(encoding="utf-8")):
        tid = item["data"]["id"]
        anns = [a for a in item.get("annotations", []) if not a.get("was_cancelled")]
        if not anns:
            continue
        ents, intent, sentiment = [], None, None
        for r in anns[-1]["result"]:
            v = r.get("value", {})
            if r.get("from_name") == "entities" and v.get("labels"):
                s, e = clean_span(texts[tid], v["start"], v["end"])
                if s < e:
                    ents.append((s, e, v["labels"][0]))
            elif r.get("from_name") == "intent":
                intent = v["choices"][0]
            elif r.get("from_name") == "sentiment":
                sentiment = v["choices"][0]
        out[tid] = {"entities": sorted(set(ents)), "intent": intent, "sentiment": sentiment}
    missing = [t for t in texts if t not in out]
    if missing:
        sys.exit(f"❌ {len(missing)} text(s) not labeled in {path.name}: {missing[:6]}")
    incomplete = [t for t, v in out.items() if not v["intent"] or not v["sentiment"]]
    if incomplete:
        sys.exit(f"❌ texts missing intent or sentiment: {incomplete}")
    return out


def locate(text, span, used):
    """Find a judge entity's character position: the first occurrence not already used."""
    for m in re.finditer(re.escape(span), text):
        if (m.start(), m.end()) not in used:
            return m.start(), m.end()
    for m in re.finditer(re.escape(span), text, re.I):
        if (m.start(), m.end()) not in used:
            return m.start(), m.end()
    return None


def load_judge(texts):
    if not JUDGE.exists():
        sys.exit(f"❌ {JUDGE.relative_to(ROOT)} not found. Run the Claude autograder first.")
    out, not_found = {}, []
    for line in JUDGE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        r = json.loads(line)
        tid = r["id"]
        used, ents = set(), []
        for e in r.get("entities", []):
            span = e["text"].strip(EDGE)
            for suffix in ("'s", "’s"):
                if span.endswith(suffix):
                    span = span[: -len(suffix)]
            pos = locate(texts[tid], span, used)
            if pos is None:
                not_found.append(f'{tid}: "{e["text"]}"')
                continue
            used.add(pos)
            ents.append((pos[0], pos[1], e["label"]))
        out[tid] = {"entities": sorted(ents), "intent": r["intent"], "sentiment": r["sentiment"]}
    missing = [t for t in texts if t not in out]
    if missing:
        sys.exit(f"❌ autograder labels missing for: {missing[:6]}")
    return out, not_found


def ner_scores(human, judge, texts, ids):
    """Exact = same characters and same type. Partial = overlapping characters and same type."""
    per_type = {t: Counter() for t in ENTITY_TYPES}
    rows = []
    for tid in ids:
        h, j = human[tid]["entities"], judge[tid]["entities"]
        matched_j = set()
        for hs, he, hl in h:
            exact = next((k for k, (js, je, jl) in enumerate(j)
                          if k not in matched_j and (js, je, jl) == (hs, he, hl)), None)
            if exact is not None:
                matched_j.add(exact)
                per_type[hl]["exact"] += 1
                per_type[hl]["partial"] += 1
                continue
            partial = next((k for k, (js, je, jl) in enumerate(j)
                            if k not in matched_j and jl == hl and js < he and hs < je), None)
            other = next((k for k, (js, je, jl) in enumerate(j)
                          if k not in matched_j and js < he and hs < je), None)
            if partial is not None:
                matched_j.add(partial)
                per_type[hl]["partial"] += 1
                js, je, _ = j[partial]
                rows.append([tid, texts[tid][hs:he], hl, texts[tid][js:je], hl, "boundary"])
            elif other is not None:
                js, je, jl = j[other]
                rows.append([tid, texts[tid][hs:he], hl, texts[tid][js:je], jl, "wrong type"])
            else:
                rows.append([tid, texts[tid][hs:he], hl, "", "", "missed by Claude"])
        for k, (js, je, jl) in enumerate(j):
            if k not in matched_j and not any(js < he and hs < je and jl == hl for hs, he, hl in h):
                if not any(js < he and hs < je for hs, he, hl in h):
                    rows.append([tid, "", "", texts[tid][js:je], jl, "extra in Claude"])
        for _, _, hl in h:
            per_type[hl]["human"] += 1
        for _, _, jl in j:
            if jl in per_type:
                per_type[jl]["judge"] += 1
    return per_type, rows


def prf(tp, n_judge, n_human):
    p = tp / n_judge if n_judge else 0.0
    r = tp / n_human if n_human else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def confusion(h, j, labels):
    c = Counter(zip(h, j))
    return table(["Gold ↓ / Claude →"] + labels,
                 [[a] + [c[(a, b)] or "·" for b in labels] for a in labels])


def main():
    rows = list(csv.DictReader(open(TEXTS, encoding="utf-8")))
    texts = {r["id"]: r["text"] for r in rows}
    source = {r["id"]: r["source"] for r in rows}
    ids = [r["id"] for r in rows]
    human = load_human(texts, HUMAN)
    judge, not_found = load_judge(texts)

    per_type, ner_rows = ner_scores(human, judge, texts, ids)
    tot = Counter()
    ner_table = []
    for t in ENTITY_TYPES:
        c = per_type[t]
        tot.update(c)
        if c["human"] or c["judge"]:
            p, r, f = prf(c["exact"], c["judge"], c["human"])
            pp, pr, pf = prf(c["partial"], c["judge"], c["human"])
            ner_table.append([t, c["human"], c["judge"], f"{p:.2f}", f"{r:.2f}", f"{f:.2f}", f"{pf:.2f}"])
    p, r, f = prf(tot["exact"], tot["judge"], tot["human"])
    pp, pr, pf = prf(tot["partial"], tot["judge"], tot["human"])
    ner_table.append(["**All**", tot["human"], tot["judge"], f"{p:.2f}", f"{r:.2f}", f"{f:.2f}", f"{pf:.2f}"])

    def agree(name, a, b):
        k = cohen_kappa(a, b)
        return [name, len(a), f"{percent_agreement(a, b):.1%}", "n/a" if k is None else f"{k:.2f}", interpret(k)]

    hi = [human[t]["intent"] for t in ids]
    ji = [judge[t]["intent"] for t in ids]
    hs = [human[t]["sentiment"] for t in ids]
    js = [judge[t]["sentiment"] for t in ids]
    fb = [t for t in ids if source[t] == "feedback"]
    hs_fb = [human[t]["sentiment"] for t in fb]
    js_fb = [judge[t]["sentiment"] for t in fb]

    intent_labels = sorted(set(hi) | set(ji))
    sent_labels = [s for s in ["Positive", "Neutral", "Negative", "Mixed"] if s in set(hs) | set(js)]

    LABELS_CSV.parent.mkdir(exist_ok=True)
    with open(LABELS_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "source", "text", "gold_intent", "claude_intent", "gold_sentiment", "claude_sentiment",
                    "gold_entities", "claude_entities"])
        for t in ids:
            fmt = lambda ents: "; ".join(f"{texts[t][s:e]}={l}" for s, e, l in ents)
            w.writerow([t, source[t], texts[t], human[t]["intent"], judge[t]["intent"], human[t]["sentiment"],
                        judge[t]["sentiment"], fmt(human[t]["entities"]), fmt(judge[t]["entities"])])

    human_dist = Counter(hs)
    md = ["# Text annotation: Claude vs. golden set (NER, intent, sentiment)", "",
          f"- **Texts:** {len(ids)} ({Counter(source.values())['command']} voice commands, "
          f"{len(fb)} customer messages)",
          "- **Golden set:** labeled by a human annotator",
          "- **Evaluated:** Claude, labeling the same texts with the same guidelines (`guidelines/text_guidelines.md`)", "",
          "## 1. Named entities", "",
          "Exact = same words and same type. Partial = overlapping words and same type.", "",
          table(["Type", "Gold", "Claude", "Precision", "Recall", "F1 (exact)", "F1 (partial)"], ner_table), "",
          "**Entity errors:**", "",
          table(["Text", "Gold span", "Gold type", "Claude span", "Claude type", "Kind"], ner_rows)
          if ner_rows else "None.", ""]
    if not_found:
        md += [f"**Claude entities not found in the text** (not counted): {', '.join(not_found)}", ""]

    md += ["## 2. Intent", "",
           table(["Label", "Items", "Accuracy", "Kappa", "Strength"], [agree("Intent", hi, ji)]), "",
           "**Confusion matrix:**", "", confusion(hi, ji, intent_labels), "",
           "**Intent errors:**", "",
           table(["Text", "Message", "Gold", "Claude"],
                 [[t, texts[t], human[t]["intent"], judge[t]["intent"]] for t in ids
                  if human[t]["intent"] != judge[t]["intent"]]) if hi != ji else "None.", "",
           "## 3. Sentiment", "",
           table(["Label", "Items", "Accuracy", "Kappa", "Strength"],
                 [agree("Sentiment (all texts)", hs, js), agree("Sentiment (customer messages only)", hs_fb, js_fb)]), "",
           "Gold label distribution: " + ", ".join(f"{k} {v}" for k, v in human_dist.most_common()), "",
           "**Confusion matrix:**", "", confusion(hs, js, sent_labels), "",
           "**Sentiment errors:**", "",
           table(["Text", "Message", "Gold", "Claude"],
                 [[t, texts[t], human[t]["sentiment"], judge[t]["sentiment"]] for t in ids
                  if human[t]["sentiment"] != judge[t]["sentiment"]]) if hs != js else "None.", ""]

    SUMMARY.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"\nSaved {SUMMARY.relative_to(ROOT)} and {LABELS_CSV.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
