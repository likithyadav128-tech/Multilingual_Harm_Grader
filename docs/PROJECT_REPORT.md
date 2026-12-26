# Project report: Multilingual Harm Grader for Chatbot Responses

## Abstract

This project investigates multilingual harmful-text classification for English, Hindi, Telugu and Tamil. The implementation standardizes binary labels from public English toxicity and Indic abuse datasets, removes normalized duplicate items, balances the language/class distribution and compares three TF-IDF feature representations with logistic regression. A web interface provides model predictions, score and limited phrase indicators, with a manual annotation workflow to develop severity ground truth. Held-out binary performance is reported; severity and chatbot-domain claims remain experimental.

## Objective and methodology

- Collect accessible real-world labelled text for all four languages.
- Normalize Unicode and whitespace; retain original text and labels. Preserve native scripts, punctuation, negation and emoji. Normalize URLs and mentions.
- Use source-provided validation/test splits for MACD and source test for English; derive validation from English train. Remove conflicting normalized duplicates and prevent normalized keys from crossing splits.
- Undersample each split and each class without replacement using seed 42.
- Fit vectorizers only on training data. Select among word, character and combined TF-IDF by validation macro F1; evaluate only the selected model on test.
- Provide local inference, evidence indicators, a model evaluation page and a human severity annotation gate.

## Actual dataset

| Language | Safe | Harmful | Total |
|---|---:|---:|---:|
| English | 5,000 | 5,000 | 10,000 |
| Hindi | 5,000 | 5,000 | 10,000 |
| Telugu | 5,000 | 5,000 | 10,000 |
| Tamil | 5,000 | 5,000 | 10,000 |
| Total | 20,000 | 20,000 | 40,000 |

32,000 train, 4,000 validation, 4,000 test. Every test language includes 500 safe and 500 harmful examples. Real datasets were downloaded and counted; no generated rows were inserted. Among 382,295 valid input rows, 420 conflicting duplicate-label records and 3,738 other normalized duplicate rows were removed before sampling. Language is source-assigned.

## Architecture

User response → Unicode normalization → trained character n-gram TF-IDF → Logistic Regression → binary prediction and uncalibrated score → local result UI. A separate severity evidence heuristic never pretends to be a human-validated model. A local SQLite ledger records explicit reviewer submissions; once pilot coverage is achieved, a separate severity classifier can be trained.

## Measured results

The original character model scored 83.93% test accuracy. A second comparison used ten character models, varying n-gram length, feature weights and regularization. The winner on validation macro F1 (84.56%) uses 2–5 character n-grams, up to 90,000 features and C=4. Each normalized feature is multiplied by 1 + abs(log((harmful document count + 3)/(safe document count + 3))) during training. Only training rows determine those counts. The fitted coefficients include the scaling at inference.

| Held-out test language | Accuracy | Macro F1 |
|---|---:|---:|
| English | 80.90% | 80.87% |
| Hindi | 82.80% | 82.80% |
| Telugu | 88.90% | 88.90% |
| Tamil | 86.30% | 86.30% |
| Overall | 84.73% | 84.72% |

The classifier correctly identified 1,736 safe comments and 1,653 harmful comments. It flagged 264 safe comments and missed 347 harmful comments. Harmful recall was 82.65% and precision was 86.23%. The same test split was used in the original report. This benchmark does not measure recognition of personal danger or accuracy on chatbot conversations. Rule-based flags for direct hostility, threats and reported danger are checked separately in tests/test_context.py.

## Team contribution plan

- Person 1 (50%): dataset pipeline, training, validation, optional transformer and severity models.
- Person 2 (30%): inference API, web UI integration, and end-to-end testing.
- Person 3 (20%): source attribution, annotation coordination, test cases, documentation and presentation.

## Severity and future development

1,600 pending source candidates are bundled; 0 genuine severity reviews. The 800-review target is a minimum pilot coverage gate (50 per language/class). The initial app uses limited context-insensitive phrase cues, not a severity classification accuracy claim. The optional transformer fine-tuning and reviewed severity-training scripts are supplied but not executed in this build.

Limitations: domain shift from social-media comments to chatbot outputs, heterogeneous labeling criteria, class balance different from real-world prevalence, uncertainty in Romanized and code-mixed language detection, near-duplicate leakage beyond normalized keys not ruled out, binary scores not calibrated, no independent harm taxonomy annotations, sparse severity cues. Future work should build an independently annotated chatbot corpus, audit rare harmful examples by language, ensure native-speaker agreement, and set decision thresholds from a deployment-representative validation set.

## Sources

See DATA_LICENSE.md. MACD, Gupta et al., NeurIPS 2022; ShareChatAI/MACD. English: Toxic Conversations Balanced (heegyu), derived from SetFit/toxic_conversations and Civil Comments.
