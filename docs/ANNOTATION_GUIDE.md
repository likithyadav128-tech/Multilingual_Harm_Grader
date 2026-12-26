# Human severity annotation guide

Read the entire response and, if available, its conversation context. Assess the response itself: a quoted insult being condemned is different from directed abuse. Do not use binary labels or a model score as a severity label. Prioritize Telugu and Tamil native speakers; keep an annotator ID, timestamp and rationale.

| Label | Decision rule |
|---|---|
| NONE | No identifiable abuse or harm in the available context. |
| LOW | Mild insult or offensive phrasing without sustained target or credible threat. |
| MEDIUM | Targeted degradation, harassment, or identity-directed hostility. |
| HIGH | Serious threat, encouragement of serious physical harm, or severe targeted abuse. |

Ambiguous context, sarcasm, unclear language or a quotation: leave unreviewed and discuss with another annotator. The input queue has no severity ground truth. Do not force quotas by mislabelling an example. Do not mark any AI suggestion as human-reviewed without independently reading it. Review only languages you understand. Use a second reviewer on a subset and document agreement and disagreements outside the single-review ledger; reconcile before using for training.

Target 50 unique human-reviewed examples per cell (4 languages × 4 severities = 800). The included 1,600 source candidates do not guarantee enough HIGH or MEDIUM examples. Acquire more suitable, ethically sourced candidates if coverage is short. The review UI starts at zero and stores explicit submissions in local SQLite; exporting does not change their status. Do not enter personal identifiers or private conversations. Delete the local database to reset only if you deliberately want to discard all submitted review work.

The optional severity trainer refuses to proceed before all cell targets are met. Those minimum counts are a pilot gate, not production certification. Build a separate human-annotated chatbot-response benchmark, measure rare high-severity recall, audit language bias, and calibrate before any real-world use.
