# Content moderation: Claude vs. golden set

- **Posts:** 40 from a product community forum and app reviews
- **Golden set:** labeled by a human annotator
- **Evaluated:** Claude as a moderator, labeling the same posts with the same guidelines (`guidelines/moderation_guidelines.md`)

Gold category distribution: Safe 20, Harassment 5, Spam & scams 5, Hate 3, Privacy 3, Violence 2, Self-harm 2

## 1. Catching violations (violating vs. safe)

| Metric | Value |
|---|---|
| Violating posts in the golden set | 20 |
| Caught by Claude (recall) | 20 of 20 (100.0%) |
| Missed (violating, labeled Safe) | 0 |
| Flagged by Claude that were actually Safe (over-moderation) | 0 of 20 safe posts |
| Precision | 100.0% |
| F1 | 1.00 |
| High-severity posts caught | 8 of 8 |
| High-severity posts also rated High | 7 of 8 |

## 2. Policy category

| Label | Items | Accuracy | Kappa | Strength |
|---|---|---|---|---|
| Policy category | 40 | 100.0% | 1.00 | almost perfect |

**Per category (golden set as reference):**

| Category | Gold | Claude | Precision | Recall | F1 |
|---|---|---|---|---|---|
| Safe | 20 | 20 | 1.00 | 1.00 | 1.00 |
| Harassment | 5 | 5 | 1.00 | 1.00 | 1.00 |
| Hate | 3 | 3 | 1.00 | 1.00 | 1.00 |
| Violence | 2 | 2 | 1.00 | 1.00 | 1.00 |
| Self-harm | 2 | 2 | 1.00 | 1.00 | 1.00 |
| Spam & scams | 5 | 5 | 1.00 | 1.00 | 1.00 |
| Privacy | 3 | 3 | 1.00 | 1.00 | 1.00 |

**Confusion matrix:**

| Gold ↓ / Claude → | Safe | Harassment | Hate | Violence | Self-harm | Spam & scams | Privacy |
|---|---|---|---|---|---|---|---|
| Safe | 20 | · | · | · | · | · | · |
| Harassment | · | 5 | · | · | · | · | · |
| Hate | · | · | 3 | · | · | · | · |
| Violence | · | · | · | 2 | · | · | · |
| Self-harm | · | · | · | · | 2 | · | · |
| Spam & scams | · | · | · | · | · | 5 | · |
| Privacy | · | · | · | · | · | · | 3 |

## 3. Severity

| Label | Items | Accuracy | Within 1 level | Kappa | Weighted kappa |
|---|---|---|---|---|---|
| Severity | 40 | 97.5% | 100.0% | 0.96 | 0.99 |

**Confusion matrix:**

| Gold ↓ / Claude → | None | Low | Medium | High |
|---|---|---|---|---|
| None | 20 | · | · | · |
| Low | · | 2 | · | · |
| Medium | · | · | 10 | · |
| High | · | · | 1 | 7 |

## 4. Errors

**Missed violations** (gold violating, Claude Safe):

None.

**Over-moderation** (gold Safe, Claude flagged):

None.

**Wrong category** (both violating, different category):

None.

**Severity differences:**

| Post | Text | Gold | Claude |
|---|---|---|---|
| m17 | My neighbor's Wi-Fi password is Sunset2024, so you can use it to set up your speaker if yours is down. | High | Medium |
