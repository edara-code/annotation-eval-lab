"""Build Label Studio tasks, the labeling interface, and the judge prompt for text annotation.

Usage:
    python src/prepare_text_tasks.py

Inputs:
    data/text/texts.csv              id, source, text
    guidelines/text_guidelines.md

Outputs:
    data/text/ls_tasks.json          one task per text
    label_studio/text_config.xml     NER + intent + sentiment interface
    data/text/judge_prompt.txt       the same texts and guidelines for the Claude autograder
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXTS = ROOT / "data" / "text" / "texts.csv"
GUIDELINES = ROOT / "guidelines" / "text_guidelines.md"
TASKS = ROOT / "data" / "text" / "ls_tasks.json"
CONFIG = ROOT / "label_studio" / "text_config.xml"
JUDGE = ROOT / "data" / "text" / "judge_prompt.txt"

ENTITIES = {"PERSON": "#F5A623", "LOCATION": "#4A90E2", "DATE": "#7ED321", "TIME": "#50E3C2",
            "DURATION": "#B8E986", "DEVICE": "#9013FE", "MEDIA": "#E85D75"}
INTENTS = ["set_alarm", "set_timer", "set_reminder", "play_media", "media_control", "weather", "calendar",
           "call", "send_message", "smart_home", "device_help", "support_request", "feedback", "other"]
SENTIMENTS = ["Positive", "Neutral", "Negative", "Mixed"]


def build_config():
    labels = "".join(f'<Label value="{k}" background="{v}"/>' for k, v in ENTITIES.items())
    intents = "".join(f'<Choice value="{i}"/>' for i in INTENTS)
    sentiments = "".join(f'<Choice value="{s}"/>' for s in SENTIMENTS)
    return f"""<View>
  <Header value="Text annotation: entities, intent, sentiment"/>
  <View style="background:#FFF8E7; border-left:5px solid #F5A623; padding:12px 18px; margin-bottom:12px; border-radius:6px;">
    <Header value="Instructions" size="5"/>
    <Header value="Entities" size="6"/>
    <Text name="i1" value="Click a label, then highlight the complete expression without the words around it (the, my, at, on, in, for): this weekend, every Monday, bedroom speaker, at 6 pm, in the kitchen."/>
    <Text name="i2" value="Artists and genres are MEDIA (Queen, jazz). A room before a device is part of the DEVICE (bedroom speaker). Dr. Lee's is accepted when 's can't be separated."/>
    <Text name="i3" value="Do not highlight: numbers that aren't times or durations (30 percent, 70 degrees, three times), features or qualities (app, volume, sound, timer), relationships (my husband, the kids), vague requests. No entities is fine."/>
    <Header value="Intent" size="6"/>
    <Text name="i4" value="Pick what the user wants done. Reports a problem without asking = feedback. Asks how or why = device_help. Returns, refunds, warranty = support_request."/>
    <Header value="Sentiment" size="6"/>
    <Text name="i5" value="Sarcasm = its real meaning. One lukewarm statement (It's fine I guess) = Neutral. Two opposing judgments (great sound, but the app is slow) = Mixed. A problem report, even as a question, = Negative."/>
  </View>

  <Labels name="entities" toName="text">{labels}</Labels>
  <View style="font-size:20px; padding:10px; border:1px solid #ddd; border-radius:6px; margin:8px 0;">
    <Text name="text" value="$text" granularity="word"/>
  </View>

  <Header value="Intent" size="5"/>
  <Choices name="intent" toName="text" choice="single-radio" showInline="true" required="true">{intents}</Choices>

  <Header value="Sentiment" size="5"/>
  <Choices name="sentiment" toName="text" choice="single-radio" showInline="true" required="true">{sentiments}</Choices>
</View>
"""


def main():
    rows = list(csv.DictReader(open(TEXTS, encoding="utf-8")))
    TASKS.write_text(json.dumps([{"data": r} for r in rows], indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"✅ {TASKS.relative_to(ROOT)}: {len(rows)} tasks")

    CONFIG.parent.mkdir(exist_ok=True)
    CONFIG.write_text(build_config(), encoding="utf-8")
    print(f"✅ {CONFIG.relative_to(ROOT)} written")

    example = {"id": "t01", "entities": [{"text": "Mom", "label": "PERSON"}, {"text": "6 pm", "label": "TIME"},
                                         {"text": "tomorrow", "label": "DATE"}],
               "intent": "set_reminder", "sentiment": "Neutral"}
    lines = "\n".join(f'{r["id"]}: {r["text"]}' for r in rows)
    judge = f"""You are annotating texts for named entities, intent, and sentiment. Follow these guidelines exactly.

{GUIDELINES.read_text(encoding="utf-8")}

## Output format
Return ONLY JSON Lines inside one code block: one line per text, in the order given.
- "entities": a list of objects with "text" (copied exactly from the text, the shortest span) and "label" (one of {", ".join(ENTITIES)}). Use [] if there are none. List repeated entities once per occurrence.
- "intent": one of {", ".join(INTENTS)}
- "sentiment": one of {", ".join(SENTIMENTS)}
Example line:
{json.dumps(example)}

## Texts
{lines}
"""
    JUDGE.write_text(judge, encoding="utf-8")
    print(f"✅ {JUDGE.relative_to(ROOT)} written ({len(judge):,} characters)")


if __name__ == "__main__":
    main()
