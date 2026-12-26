# HarmGrader — Idea 33
**Multilingual Harm Grader for Chatbot Responses** · B.Tech AI & Data Science · NLP mini-project

A working academic prototype for English, Hindi, Telugu, and Tamil. No external API key is needed. It includes a trained binary classifier, real balanced source data, held-out evaluation, a browser dashboard, a REST API, and a local human severity-review workflow.

## Quick start (Windows)

1. Extract the ZIP to a folder on your computer.
2. Install Python **3.12 (64-bit)** if you do not already have it. On the installer enable "Add Python to PATH".
3. Double-click `run_windows.bat`. It uses a compatible Python installation if available or sets up a virtual environment.
4. The launcher opens **http://127.0.0.1:8010** in your browser. Leave the terminal open.

Or use PowerShell/Command Prompt from the extracted project folder:

```cmd
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

If Python is installed without the `py` launcher, use `python -m venv .venv`. If port 8000 is occupied, run `python app.py --port 8080` in the environment. Use the URL corresponding to the port. On Linux/macOS use `sh run.sh`. Dependencies require an internet connection during installation; the analysis itself runs offline using the included trained model.

## What the app does

- **Analyze response:** enter or choose one of four languages; the trained TF-IDF/logistic model returns a binary classification and uncalibrated score. Auto mode identifies supported native scripts, not the spoken language of Latin transliterations.
- **Severity suggestion:** limited phrase cues highlight possible insults, degradation, and threats. These are explicitly provisional; unresolved harmful predictions show UNREVIEWED. The score is not a severity score. It is not a trained four-class severity model yet.
- **Model evaluation:** actual per-language metrics, validation comparison, and held-out confusion matrix.
- **Severity review:** load candidates from the included queue; independently choose a severity, record an annotator ID and attest to your review. Review progress and CSV export are persisted to a local database. No pre-labelled human reviews are bundled.

## Actual dataset and model

40,000 unique normalized examples: 10,000 per language (5,000 non-toxic/non-abusive, 5,000 toxic/abusive). Source labels are preserved. Training 32,000, validation 4,000, test 4,000; 50/50 within every language and split. Exact normalized and punctuation-insensitive duplicates were removed, but semantic near-duplicates may remain. Latin-script examples may be code-mixed; source language is not independently verified. The annotation queue contains 1,600 training-pool candidates, **0 human-reviewed severity examples**.

The selected classifier uses character TF-IDF and logistic regression. Training weights favor features that occur more often in one class. Validation macro F1 selected the best of ten configurations. On 4,000 held-out social comments the classifier achieved 84.725% accuracy, 84.718% macro F1, 86.228% harmful precision and 82.650% harmful recall. These metrics cover the binary classifier only.

The assessment also flags selected direct threats and hostile statements. A first-person danger report can produce **Danger reported** and a HIGH review priority even with a low abuse score. These phrase rules are provisional. They can miss paraphrases and misread quotations, negation and context. The score cannot establish personal safety.

See `reports/classification_audit.csv` for results on every split. Only the test split measures held-out performance. Run `python -m src.tune` to regenerate both Python and browser models. Restart the server and refresh the page afterward.

See `reports/metrics.json`, `reports/language_metrics.csv`, `reports/baseline_comparison.csv`, `reports/balanced_distribution.csv` and `docs/PROJECT_REPORT.md`.

## Reproduce the entire baseline

Run these commands in the activated Python environment, or prefix each with `.venv\Scripts\python.exe` on Windows.

```sh
python -m src.download
python -m src.prepare
python -m src.tune
python -m unittest discover -s tests -v
```

The downloader uses public English Toxic Conversations Balanced and MACD Hindi/Telugu/Tamil sources; it records input hashes. It requires internet access. The preparation script keeps the original source holdout splits (English validation derived from its train split), deduplicates, balances, and creates a severity annotation queue from the training pool. Raw files are not in the ZIP because they are reproducibly downloadable.

## Optional XLM-RoBERTa (GPU recommended)

```sh
python -m pip install -r requirements-transformer.txt
python -m src.train_transformer
python -m src.predict_transformer "Thank you for your question."
```

The optional fine-tuning program uses the same splits, selects by validation macro F1, and saves test results to `reports/xlm_metrics.json`. It was not executed in this build; no transformer weights or scores are claimed. For GPU installation consult your PyTorch platform/CUDA setup. The web demo intentionally uses the tested, bundled CPU baseline. If GPU memory is low, set `--batch-size 2 --gradient-accumulation 8`. Internet, sufficient disk space, and substantial compute are required.

## Human severity model

Review candidates using the UI and guide `docs/ANNOTATION_GUIDE.md`. The target is 50 genuine reviews for each of 16 language × severity cells, minimum 800. The supplied candidates may not cover all severe categories; collect more rather than forcing labels. Once every cell meets the target:

```sh
python -m src.train_severity
```

This trains and evaluates a separate four-class experimental classifier on reviewed data. Restart the app to use it. The training script refuses to run when the pilot target isn't met. A separate real chatbot benchmark and human QA are required before actual deployment.

## REST API example

POST `http://127.0.0.1:8000/api/analyze` with JSON `{"text":"Thank you for asking.","language":"English"}`. Other routes: GET `/api/metrics`, GET `/api/progress`, GET `/api/candidate?language=Tamil`, POST `/api/review`, GET `/api/reviews.csv`. Start locally; this prototype does not provide login, production security, or server deployment. The analysis endpoint does not persist text. Human reviews are deliberately saved in `data/reviews.sqlite3`.

## Project layout

```
app.py                     local HTTP backend
web/                       responsive interface (HTML, CSS, JavaScript)
src/download.py            public dataset download & checksum
src/prepare.py             normalization, label mapping, balancing, splitting
src/train.py               trained word/char/combined baseline comparison
src/inference.py           model inference and provisional severity cues
src/reviews.py             human review workflow
src/train_severity.py      gated severity-model training
src/train_transformer.py   optional multilingual transformer fine-tuning
models/binary.joblib       actual trained binary model (trusted bundle)
data/processed/            balanced data, three split CSVs, severity candidates
reports/                   actual reproducible dataset and model metrics
docs/                      report and human annotation guide
tests/                     unittest smoke tests
```

## License & limitations

Academic non-commercial use only. Review `DATA_LICENSE.md` for dataset citations and CC BY-NC-SA conditions. Do not expose the local web server to the public or use the model as a sole safety decision-maker. It can make false negatives and false positives. The model learns proxy labels rather than all forms of harm (medical misinformation, manipulation, self-harm responses, etc. are not independently covered).
