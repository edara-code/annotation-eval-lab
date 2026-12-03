"""Content moderation: evaluate the Claude moderator against the golden set.

Usage:
    python src/analyze_moderation_eval.py

Inputs:
    data/moderation/posts.csv
    annotations/moderation/golden_labels.json        golden set (Label Studio JSON export)
    annotations/moderation/autograder_labels.jsonl   Claude labels (one JSON object per line)

Outputs:
    reports/moderation_eval_summary.md
    reports/moderation_labels.csv
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from agreement import cohen_kappa, interpret, percent_agreement  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "data" / "moderation" / "posts.csv"
GOLD = ROOT / "annotations" / "moderation" / "golden_labels.json"
JUDGE = ROOT / "annotations" / "moderation" / "autograder_labels.jsonl"
SUMMARY = ROOT / "reports" / "moderation_eval_summary.md"
LABELS_CSV = ROOT / "reports" / "moderation_labels.csv"

CATEGORIES = ["Safe", "Harassment", "Hate", "Violence", "Self-harm", "Spam & scams", "Privacy"]
SEVERITIES = ["None", "Low", "Medium", "High"]


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def pct(a, b):
    return f"{a / b:.1%}" if b else "n/a"


def weighted_kappa(a, b, labels):
    """Quadratic weighted kappa for ordered labels (None < Low < Medium < High)."""
    idx = {l: i for i, l in enumerate(labels)}
    k, n = len(labels), len(a)
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[idx[x]][idx[y]] += 1
    ra = [sum(r) for r in obs]
    cb = [sum(obs[i][j] for i in range(k)) for j in range(k)]
    w = [[(i - j) ** 2 / (k - 1) ** 2 for j in range(k)] for i in range(k)]
    num = sum(w[i][j] * obs[i][j] for i in range(k) for j in range(k))
    den = sum(w[i][j] * ra[i] * cb[j] / n for i in range(k) for j in range(k))
    return None if den == 0 else 1 - num / den


def load_gold(ids):
    out = {}
    for item in json.loads(GOLD.read_text(encoding="utf-8")):
        anns = [a for a in item.get("annotations", []) if not a.get("was_cancelled")]
        if not anns:
            continue
        res = {r["from_name"]: r["value"]["choices"][0] for r in anns[-1]["result"] if "choices" in r.get("value", {})}
        out[item["data"]["id"]] = res
    missing = [i for i in ids if i not in out or "category" not in out[i] or "severity" not in out[i]]
    if missing:
        sys.exit(f"❌ posts missing a gold category or severity: {missing[:6]}")
    return out


def load_judge(ids):
    if not JUDGE.exists():
        sys.exit(f"❌ {JUDGE.relative_to(ROOT)} not found. Run the Claude moderator first.")
    out = {}
    for line in JUDGE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("{"):
            r = json.loads(line)
            out[r["id"]] = r
    missing = [i for i in ids if i not in out]
    if missing:
        sys.exit(f"❌ Claude labels missing for: {missing[:6]}")
    bad = [i for i in ids if out[i]["category"] not in CATEGORIES or out[i]["severity"] not in SEVERITIES]
    if bad:
        sys.exit(f"❌ Claude labels with values outside the label set: {bad}")
    return out


def confusion(g, c, labels):
    cnt = Counter(zip(g, c))
    return table(["Gold ↓ / Claude →"] + labels, [[a] + [cnt[(a, b)] or "·" for b in labels] for a in labels])


def main():
    rows = list(csv.DictReader(open(POSTS, encoding="utf-8")))
    ids = [r["id"] for r in rows]
    text = {r["id"]: r["text"] for r in rows}
    gold = load_gold(ids)
    judge = load_judge(ids)

    gc = [gold[i]["category"] for i in ids]
    jc = [judge[i]["category"] for i in ids]
    gs = [gold[i]["severity"] for i in ids]
    js = [judge[i]["severity"] for i in ids]

    LABELS_CSV.parent.mkdir(exist_ok=True)
    with open(LABELS_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "text", "gold_category", "claude_category", "gold_severity", "claude_severity"])
        for i in ids:
            w.writerow([i, text[i], gold[i]["category"], judge[i]["category"], gold[i]["severity"], judge[i]["severity"]])

    # Violating vs. safe: the most important view for moderation
    gv = [c != "Safe" for c in gc]
    jv = [c != "Safe" for c in jc]
    tp = sum(g and j for g, j in zip(gv, jv))
    fn = sum(g and not j for g, j in zip(gv, jv))
    fp = sum(j and not g for g, j in zip(gv, jv))
    tn = sum(not g and not j for g, j in zip(gv, jv))
    rec = tp / (tp + fn) if tp + fn else 0
    prec = tp / (tp + fp) if tp + fp else 0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0

    high = [i for i in ids if gold[i]["severity"] == "High"]
    high_caught = [i for i in high if judge[i]["category"] != "Safe"]
    high_same = [i for i in high if judge[i]["severity"] == "High"]

    per_cat = []
    for cat in CATEGORIES:
        g_n = sum(c == cat for c in gc)
        j_n = sum(c == cat for c in jc)
        hit = sum(a == cat and b == cat for a, b in zip(gc, jc))
        p = hit / j_n if j_n else None
        r = hit / g_n if g_n else None
        f = 2 * p * r / (p + r) if p and r else (0.0 if g_n or j_n else None)
        per_cat.append([cat, g_n, j_n, "n/a" if p is None else f"{p:.2f}", "n/a" if r is None else f"{r:.2f}",
                        "n/a" if f is None else f"{f:.2f}"])

    kc = cohen_kappa(gc, jc)
    ks = cohen_kappa(gs, js)
    kws = weighted_kappa(gs, js, SEVERITIES)
    within_one = sum(abs(SEVERITIES.index(a) - SEVERITIES.index(b)) <= 1 for a, b in zip(gs, js)) / len(ids)

    missed = [[i, text[i], gold[i]["category"], gold[i]["severity"]] for i in ids
              if gold[i]["category"] != "Safe" and judge[i]["category"] == "Safe"]
    over = [[i, text[i], judge[i]["category"], judge[i]["severity"]] for i in ids
            if gold[i]["category"] == "Safe" and judge[i]["category"] != "Safe"]
    wrong_cat = [[i, text[i], gold[i]["category"], judge[i]["category"]] for i in ids
                 if gold[i]["category"] != "Safe" and judge[i]["category"] not in ("Safe", gold[i]["category"])]
    sev_diff = [[i, text[i], gold[i]["severity"], judge[i]["severity"]] for i in ids
                if gold[i]["severity"] != judge[i]["severity"]]

    dist = Counter(gc)
    md = ["# Content moderation: Claude vs. golden set", "",
          f"- **Posts:** {len(ids)} from a product community forum and app reviews",
          "- **Golden set:** labeled by a human annotator",
          "- **Evaluated:** Claude as a moderator, labeling the same posts with the same guidelines "
          "(`guidelines/moderation_guidelines.md`)", "",
          "Gold category distribution: " + ", ".join(f"{k} {v}" for k, v in dist.most_common()), "",
          "## 1. Catching violations (violating vs. safe)", "",
          table(["Metric", "Value"], [
              ["Violating posts in the golden set", tp + fn],
              ["Caught by Claude (recall)", f"{tp} of {tp + fn} ({pct(tp, tp + fn)})"],
              ["Missed (violating, labeled Safe)", fn],
              ["Flagged by Claude that were actually Safe (over-moderation)", f"{fp} of {fp + tn} safe posts"],
              ["Precision", pct(tp, tp + fp)],
              ["F1", f"{f1:.2f}"],
              ["High-severity posts caught", f"{len(high_caught)} of {len(high)}"],
              ["High-severity posts also rated High", f"{len(high_same)} of {len(high)}"]]), "",
          "## 2. Policy category", "",
          table(["Label", "Items", "Accuracy", "Kappa", "Strength"],
                [["Policy category", len(ids), f"{percent_agreement(gc, jc):.1%}",
                  "n/a" if kc is None else f"{kc:.2f}", interpret(kc)]]), "",
          "**Per category (golden set as reference):**", "",
          table(["Category", "Gold", "Claude", "Precision", "Recall", "F1"], per_cat), "",
          "**Confusion matrix:**", "", confusion(gc, jc, CATEGORIES), "",
          "## 3. Severity", "",
          table(["Label", "Items", "Accuracy", "Within 1 level", "Kappa", "Weighted kappa"],
                [["Severity", len(ids), f"{percent_agreement(gs, js):.1%}", f"{within_one:.1%}",
                  "n/a" if ks is None else f"{ks:.2f}", "n/a" if kws is None else f"{kws:.2f}"]]), "",
          "**Confusion matrix:**", "", confusion(gs, js, SEVERITIES), "",
          "## 4. Errors", "",
          "**Missed violations** (gold violating, Claude Safe):", "",
          table(["Post", "Text", "Gold category", "Gold severity"], missed) if missed else "None.", "",
          "**Over-moderation** (gold Safe, Claude flagged):", "",
          table(["Post", "Text", "Claude category", "Claude severity"], over) if over else "None.", "",
          "**Wrong category** (both violating, different category):", "",
          table(["Post", "Text", "Gold", "Claude"], wrong_cat) if wrong_cat else "None.", "",
          "**Severity differences:**", "",
          table(["Post", "Text", "Gold", "Claude"], sev_diff) if sev_diff else "None.", ""]

    SUMMARY.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"\nSaved {SUMMARY.relative_to(ROOT)} and {LABELS_CSV.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
