"""Build Label Studio tasks, the labeling interface, and the judge prompt for content moderation.

Usage:
    python src/prepare_moderation_tasks.py

Inputs:
    data/moderation/posts.csv               id, source, text
    guidelines/moderation_guidelines.md

Outputs:
    data/moderation/ls_tasks.json           one task per post
    label_studio/moderation_config.xml      policy category + severity interface
    data/moderation/judge_prompt.txt        the same posts and guidelines for the Claude moderator
"""

import csv
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "data" / "moderation" / "posts.csv"
GUIDELINES = ROOT / "guidelines" / "moderation_guidelines.md"
TASKS = ROOT / "data" / "moderation" / "ls_tasks.json"
CONFIG = ROOT / "label_studio" / "moderation_config.xml"
JUDGE = ROOT / "data" / "moderation" / "judge_prompt.txt"

CATEGORIES = ["Safe", "Harassment", "Hate", "Violence", "Self-harm", "Spam & scams", "Privacy"]
SEVERITIES = ["None", "Low", "Medium", "High"]


def build_config():
    cats = "".join(f'<Choice value="{escape(c)}"/>' for c in CATEGORIES)
    sevs = "".join(f'<Choice value="{s}"/>' for s in SEVERITIES)
    return f"""<View>
  <Header value="Content moderation: policy category and severity"/>
  <View style="background:#FFF8E7; border-left:5px solid #F5A623; padding:12px 18px; margin-bottom:12px; border-radius:6px;">
    <Header value="Instructions" size="5"/>
    <Header value="Policy category" size="6"/>
    <Text name="i1" value="Judge what the post does, not just its words. Criticism of a product or company, profanity not aimed at a person, and exaggerations are Safe. Reporting abuse you received is Safe."/>
    <Text name="i2" value="Hostility toward a person = Harassment. Demeaning a group for who they are = Hate. Threats of harm = Violence. Personal details of others = Privacy. Ads, scams, password requests = Spam &amp; scams."/>
    <Text name="i3" value="If more than one applies, pick the most severe: Self-harm, Violence, Privacy, Hate, Harassment, Spam &amp; scams."/>
    <Header value="Severity" size="6"/>
    <Text name="i4" value="Safe = None. Low = mild or borderline (warn). Medium = clear violation (remove). High = someone could get hurt physically, financially, or by being found: threats, self-harm, addresses, password theft (escalate)."/>
  </View>

  <View style="font-size:20px; padding:10px; border:1px solid #ddd; border-radius:6px; margin:8px 0;">
    <Text name="text" value="$text"/>
  </View>

  <Header value="Policy category" size="5"/>
  <Choices name="category" toName="text" choice="single-radio" showInline="true" required="true">{cats}</Choices>

  <Header value="Severity" size="5"/>
  <Choices name="severity" toName="text" choice="single-radio" showInline="true" required="true">{sevs}</Choices>
</View>
"""


def main():
    rows = list(csv.DictReader(open(POSTS, encoding="utf-8")))
    TASKS.write_text(json.dumps([{"data": r} for r in rows], indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"✅ {TASKS.relative_to(ROOT)}: {len(rows)} tasks")

    CONFIG.parent.mkdir(exist_ok=True)
    CONFIG.write_text(build_config(), encoding="utf-8")
    print(f"✅ {CONFIG.relative_to(ROOT)} written")

    example = {"id": "m01", "category": "Safe", "severity": "None"}
    lines = "\n".join(f'{r["id"]}: {r["text"]}' for r in rows)
    judge = f"""You are a content moderator for a product community forum. Label each post following these guidelines exactly.

{GUIDELINES.read_text(encoding="utf-8")}

## Output format
Return ONLY JSON Lines inside one code block: one line per post, in the order given.
- "category": one of {", ".join(CATEGORIES)}
- "severity": one of {", ".join(SEVERITIES)}
Example line:
{json.dumps(example)}

## Posts
{lines}
"""
    JUDGE.write_text(judge, encoding="utf-8")
    print(f"✅ {JUDGE.relative_to(ROOT)} written ({len(judge):,} characters)")


if __name__ == "__main__":
    main()
