# Text annotation: Claude vs. golden set (NER, intent, sentiment)

- **Texts:** 40 (25 voice commands, 15 customer messages)
- **Golden set:** labeled by a human annotator
- **Evaluated:** Claude, labeling the same texts with the same guidelines (`guidelines/text_guidelines.md`)

## 1. Named entities

Exact = same words and same type. Partial = overlapping words and same type.

| Type | Gold | Claude | Precision | Recall | F1 (exact) | F1 (partial) |
|---|---|---|---|---|---|---|
| PERSON | 6 | 6 | 1.00 | 1.00 | 1.00 | 1.00 |
| LOCATION | 7 | 7 | 1.00 | 1.00 | 1.00 | 1.00 |
| DATE | 10 | 10 | 0.70 | 0.70 | 0.70 | 1.00 |
| TIME | 6 | 6 | 0.83 | 0.83 | 0.83 | 1.00 |
| DURATION | 6 | 5 | 1.00 | 0.83 | 0.91 | 0.91 |
| DEVICE | 8 | 8 | 1.00 | 1.00 | 1.00 | 1.00 |
| MEDIA | 4 | 4 | 1.00 | 1.00 | 1.00 | 1.00 |
| **All** | 47 | 46 | 0.91 | 0.89 | 0.90 | 0.99 |

**Entity errors:**

| Text | Gold span | Gold type | Claude span | Claude type | Kind |
|---|---|---|---|---|---|
| t04 | weekend | DATE | this weekend | DATE | boundary |
| t11 | Monday | DATE | every Monday | DATE | boundary |
| t26 | year | DATE | this year | DATE | boundary |
| t27 | night | TIME | every night | TIME | boundary |
| t33 | three times | DURATION |  |  | missed by Claude |

## 2. Intent

| Label | Items | Accuracy | Kappa | Strength |
|---|---|---|---|---|
| Intent | 40 | 95.0% | 0.94 | almost perfect |

**Confusion matrix:**

| Gold ↓ / Claude → | calendar | call | device_help | feedback | media_control | other | play_media | send_message | set_alarm | set_reminder | set_timer | smart_home | support_request | weather |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| calendar | 1 | · | · | · | · | · | · | · | · | · | · | · | · | · |
| call | · | 1 | · | · | · | · | · | · | · | · | · | · | · | · |
| device_help | · | · | 2 | 1 | · | · | · | · | · | · | · | · | 1 | · |
| feedback | · | · | · | 12 | · | · | · | · | · | · | · | · | · | · |
| media_control | · | · | · | · | 3 | · | · | · | · | · | · | · | · | · |
| other | · | · | · | · | · | 1 | · | · | · | · | · | · | · | · |
| play_media | · | · | · | · | · | · | 4 | · | · | · | · | · | · | · |
| send_message | · | · | · | · | · | · | · | 2 | · | · | · | · | · | · |
| set_alarm | · | · | · | · | · | · | · | · | 2 | · | · | · | · | · |
| set_reminder | · | · | · | · | · | · | · | · | · | 3 | · | · | · | · |
| set_timer | · | · | · | · | · | · | · | · | · | · | 1 | · | · | · |
| smart_home | · | · | · | · | · | · | · | · | · | · | · | 2 | · | · |
| support_request | · | · | · | · | · | · | · | · | · | · | · | · | 1 | · |
| weather | · | · | · | · | · | · | · | · | · | · | · | · | · | 3 |

**Intent errors:**

| Text | Message | Gold | Claude |
|---|---|---|---|
| t33 | I've reset it three times since Tuesday and it still won't pair with my phone. | device_help | feedback |
| t35 | Can I return this? It doesn't work with my TV. | device_help | support_request |

## 3. Sentiment

| Label | Items | Accuracy | Kappa | Strength |
|---|---|---|---|---|
| Sentiment (all texts) | 40 | 92.5% | 0.86 | almost perfect |
| Sentiment (customer messages only) | 15 | 86.7% | 0.81 | almost perfect |

Gold label distribution: Neutral 26, Negative 6, Positive 4, Mixed 4

**Confusion matrix:**

| Gold ↓ / Claude → | Positive | Neutral | Negative | Mixed |
|---|---|---|---|---|
| Positive | 4 | · | · | · |
| Neutral | · | 25 | 1 | · |
| Negative | · | · | 6 | · |
| Mixed | · | 2 | · | 2 |

**Sentiment errors:**

| Text | Message | Gold | Claude |
|---|---|---|---|
| t23 | Why does my speaker keep saying it can't connect? | Neutral | Negative |
| t31 | It's fine I guess. | Mixed | Neutral |
| t36 | Not bad for the price, not great either. | Mixed | Neutral |
