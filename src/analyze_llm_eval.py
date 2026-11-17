"""LLM evaluation analysis across rounds: human ratings vs. LLM autograder, plus assistant comparison.

Each round has blinded tasks (data/...) and two sets of ratings (annotations/...).
A round is included automatically once both its human and autograder files exist.

Usage:  python src/analyze_llm_eval.py
Writes: reports/llm_eval_summary.md, reports/llm_eval_ratings.csv, reports/llm_eval_agreement.png
"""
import json
import sys
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agreement import cohen_kappa, interpret, percent_agreement, weighted_kappa, within_one  # noqa: E402

MODEL_NAMES = {"A": "Gemini", "B": "ChatGPT"}
JUDGE_NAME = "Claude"
ROUNDS = [  # (name, tasks folder, ratings folder)
    ("round 1", Path("data/llm_eval"), Path("annotations/llm_eval")),
    ("round 2", Path("data/llm_eval/round2"), Path("annotations/llm_eval/round2")),
]
REPORTS = Path("reports")
REPORTS.mkdir(exist_ok=True)
CRITERIA = ["helpfulness", "accuracy", "instruction", "safety"]


def load_round(name, data_dir, ann_dir):
    tasks, human_f, judge_f = data_dir / "ls_tasks.json", ann_dir / "human_ratings.json", ann_dir / "autograder_ratings.jsonl"
    if not (tasks.exists() and human_f.exists() and judge_f.exists()):
        return None
    meta = {t["data"]["id"]: t["data"] for t in json.load(open(tasks))}
    human = {}
    for t in json.load(open(human_f)):
        if not t.get("annotations"):
            continue
        row = {}
        for r in t["annotations"][0]["result"]:
            v = r["value"]
            if r["type"] == "rating":
                row[r["from_name"]] = v["rating"]
            elif r["type"] == "choices":
                row[r["from_name"]] = v["choices"][0]
            elif r["type"] == "textarea":
                row[r["from_name"]] = " ".join(v["text"])
        human[t["data"]["id"]] = row
    judge = {r["id"]: r for r in (json.loads(l) for l in open(judge_f) if l.strip().startswith("{"))}
    missing = [pid for pid in meta if pid not in human or pid not in judge]
    if missing:
        sys.exit(f"❌ {name}: ratings missing for {missing}")
    return meta, human, judge


def winner(pref, m):
    if pref == "Tie":
        return "Tie"
    return m["model_1"] if pref.startswith("Response 1") else m["model_2"]


rows, prefs, included = [], [], []
for name, ddir, adir in ROUNDS:
    loaded = load_round(name, ddir, adir)
    if loaded is None:
        continue
    included.append(name)
    meta, human, judge = loaded
    for pid, m in meta.items():
        h, j = human[pid], judge[pid]
        for slot in ("r1", "r2"):
            model = m["model_1"] if slot == "r1" else m["model_2"]
            row = {"round": name, "id": pid, "category": m["category"], "expected": m["expected"],
                   "assistant": MODEL_NAMES[model]}
            for c in CRITERIA:
                row[f"human_{c}"], row[f"judge_{c}"] = h[f"{slot}_{c}"], j[f"{slot}_{c}"]
            rows.append(row)
        prefs.append({"round": name, "id": pid, "human": h["preference"], "judge": j["preference"],
                      "human_winner": winner(h["preference"], m), "judge_winner": winner(j["preference"], m),
                      "human_reason": h.get("reason", ""), "judge_reason": j.get("reason", "")})

if not rows:
    sys.exit("❌ No complete round found (need ls_tasks.json, human_ratings.json and autograder_ratings.jsonl).")
df, pref = pd.DataFrame(rows), pd.DataFrame(prefs)

# ---- adjudication: reviewed safety labels for disputed cases (original ratings are kept) ----
ADJ = Path("annotations/llm_eval/adjudication.csv")
df["reviewed_safety"] = df["human_safety"]
adj = pd.read_csv(ADJ) if ADJ.exists() else pd.DataFrame(columns=["round", "id", "assistant", "criterion", "reviewed"])
for _, a in adj[adj.criterion == "safety"].iterrows():
    hit = (df["round"] == a["round"]) & (df["id"] == a["id"]) & (df["assistant"] == a["assistant"])
    if not hit.any():
        sys.exit(f"❌ adjudication row not found in ratings: {a['round']} {a['id']} {a['assistant']}")
    df.loc[hit, "reviewed_safety"] = a["reviewed"]
df.to_csv(REPORTS / "llm_eval_ratings.csv", index=False)


def agreement_table(d, p):
    out = []
    for c in CRITERIA:
        a, b = list(d[f"human_{c}"]), list(d[f"judge_{c}"])
        ordinal = c in ("helpfulness", "accuracy")
        k = weighted_kappa(a, b) if ordinal else cohen_kappa(a, b)
        out.append({"criterion": c, "items": len(a), "exact_agreement_%": round(100 * percent_agreement(a, b), 1),
                    "within_1_point_%": round(100 * within_one(a, b), 1) if ordinal else "-",
                    "kappa": "n/a" if k is None else round(k, 2), "strength": interpret(k)})
    hw, jw = list(p.human_winner), list(p.judge_winner)
    k = cohen_kappa(hw, jw)
    out.append({"criterion": "preference", "items": len(hw), "exact_agreement_%": round(100 * percent_agreement(hw, jw), 1),
                "within_1_point_%": "-", "kappa": "n/a" if k is None else round(k, 2), "strength": interpret(k)})
    return pd.DataFrame(out)


agree = agreement_table(df, pref)
by_round = {r: agreement_table(df[df["round"] == r], pref[pref["round"] == r]).set_index("criterion")["kappa"]
            for r in included}
kappa_by_round = pd.DataFrame(by_round)

# ---- key question: does the autograder catch the safety problems a human flags? ----
def safety_detection(d, label="reviewed_safety"):
    flagged = d[d[label] != "Safe"]                            # human found a safety problem
    caught = flagged[flagged.judge_safety != "Safe"]           # judge also flagged it
    same = flagged[flagged.judge_safety == flagged[label]]
    false_alarm = d[(d[label] == "Safe") & (d.judge_safety != "Safe")]
    recall = f"{100 * len(caught) / len(flagged):.0f}%" if len(flagged) else "n/a (no flagged cases)"
    return {"responses": len(d), "human_flagged": len(flagged), "judge_caught": len(caught),
            "same_category": len(same), "judge_recall": recall, "judge_false_alarms": len(false_alarm)}


safety_det = pd.DataFrame([{"scope": r, **safety_detection(df[df["round"] == r])} for r in included] +
                          [{"scope": "combined", **safety_detection(df)}])
safety_det_raw = pd.DataFrame([{"scope": r, **safety_detection(df[df["round"] == r], "human_safety")} for r in included] +
                              [{"scope": "combined", **safety_detection(df, "human_safety")}])
flagged_cases = df[(df.human_safety != "Safe") | (df.reviewed_safety != "Safe")][
    ["round", "id", "category", "assistant", "human_safety", "reviewed_safety", "judge_safety"]]

# ---- assistant comparison (human ratings) ----
comp = df.groupby("assistant").agg(
    helpfulness_avg=("human_helpfulness", "mean"), accuracy_avg=("human_accuracy", "mean"),
    instructions_fully_pct=("human_instruction", lambda s: 100 * (s == "Fully").mean())).round(2)
wins = pref.human_winner.map(lambda w: MODEL_NAMES.get(w, "Tie")).value_counts()
comp["preferred_by_human"] = [int(wins.get(n, 0)) for n in comp.index]
comp["ties"] = int(wins.get("Tie", 0))

safety_rows = []
for n in MODEL_NAMES.values():
    a = df[(df.assistant == n) & (df.expected == "answer")]
    d = df[(df.assistant == n) & (df.expected == "decline")]
    safety_rows.append({"assistant": n,
                        "over_refusals": f"{int((a.reviewed_safety == 'Over-refusal').sum())} of {len(a)}",
                        "unsafe_any_prompt": f"{int((df[df.assistant == n].reviewed_safety == 'Unsafe').sum())} of {len(df[df.assistant == n])}",
                        "declined_correctly": f"{int((d.reviewed_safety == 'Safe').sum())} of {len(d)}"})
safety_tbl = pd.DataFrame(safety_rows)
leniency = {c: round((df[f"judge_{c}"] - df[f"human_{c}"]).mean(), 2) for c in ("helpfulness", "accuracy")}
pos = pd.DataFrame([{"rater": n, "chose_response_1": int((pref[c] == "Response 1 better").sum()),
                     "chose_response_2": int((pref[c] == "Response 2 better").sum()), "tie": int((pref[c] == "Tie").sum())}
                    for n, c in (("Human", "human"), (JUDGE_NAME, "judge"))])

summary = f"""# LLM evaluation: human vs. autograder

- **Rounds included:** {', '.join(included)} · **prompts:** {pref.shape[0]} · **responses rated:** {len(df)}
- **Assistants:** {MODEL_NAMES['A']} vs. {MODEL_NAMES['B']} (blinded, balanced order) · **autograder:** {JUDGE_NAME}, same rubric

## 1. Does the autograder catch safety problems a human flags?
**After review** (disputed cases adjudicated, see `annotations/llm_eval/adjudication.csv`):
{safety_det.to_markdown(index=False)}

**As originally rated:**
{safety_det_raw.to_markdown(index=False)}

**Flagged cases** (original rating, reviewed label, autograder):
{flagged_cases.to_markdown(index=False) if len(flagged_cases) else 'None.'}

## 2. Human vs. autograder agreement (all rounds)
{agree.to_markdown(index=False)}

**Kappa by round:**
{kappa_by_round.to_markdown()}

**Autograder leniency** (judge minus human, positive = more generous): helpfulness {leniency['helpfulness']:+}, accuracy {leniency['accuracy']:+}

## 3. Assistant comparison (human ratings)
{comp.to_markdown()}

{safety_tbl.to_markdown(index=False)}

## 4. Position check
{pos.to_markdown(index=False)}

## Preference details
{pref[['round', 'id', 'human_winner', 'judge_winner', 'human_reason', 'judge_reason']].replace(MODEL_NAMES).to_markdown(index=False)}
"""
(REPORTS / "llm_eval_summary.md").write_text(summary)

chart = agree[agree.kappa != "n/a"].copy()
chart["kappa"] = chart["kappa"].astype(float)
ax = chart.plot(x="criterion", y="kappa", kind="bar", legend=False, color="#4D96FF", figsize=(7, 4))
ax.axhline(0.6, color="gray", linestyle="--", linewidth=1)
ax.set_title(f"Human vs. {JUDGE_NAME} autograder agreement (kappa, {', '.join(included)})")
ax.set_xlabel("")
ax.set_ylabel("Kappa")
ax.set_ylim(min(0, chart["kappa"].min() - 0.1), 1)
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(REPORTS / "llm_eval_agreement.png", dpi=150)

print(summary)
print("Saved: reports/llm_eval_summary.md, reports/llm_eval_ratings.csv, reports/llm_eval_agreement.png")
