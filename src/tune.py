"""Compare compact browser-compatible models using validation macro F1."""
import json
import time
import platform
import sklearn
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from src.common import ROOT, LANGS
from src.train import model, stats


def main():
    reports = ROOT / 'reports'
    data = ROOT / 'data' / 'processed'
    train, val, test = [pd.read_csv(data / f'{s}.csv', keep_default_na=False)
                        for s in ('train', 'validation', 'test')]
    assert pd.concat([train, val, test]).id.is_unique
    started = time.time()
    scores = []
    best = None
    y = train.harm_label.to_numpy()
    for sizes in [(2, 5), (3, 6)]:
        vec = model('character')[0].set_params(ngram_range=sizes)
        x = vec.fit_transform(train.processed_text)
        v = vec.transform(val.processed_text)
        # Smooth class-conditional document frequencies, using training rows only.
        pos, neg = [np.asarray((x[y == k] > 0).sum(axis=0)).ravel() for k in (1, 0)]
        ratio = np.abs(np.log((pos + 3) / (neg + 3)))
        for weight, c in [(0, 4), (0, 16), (0.5, 4), (1, 4), (1, 12)]:
            t = time.time()
            scale = 1 + weight * ratio
            clf = LogisticRegression(C=c, solver='liblinear', max_iter=500, random_state=42)
            clf.fit(x.multiply(scale).tocsr(), y)
            # Fold feature scaling into the coefficients for ordinary TF-IDF inference.
            clf.coef_ *= scale
            name = f'{sizes[0]}–{sizes[1]} / w{weight} / C{c}'
            result = stats(val.harm_label, clf.predict(v))
            result.update(model=name, seconds=round(time.time()-t, 2))
            scores.append(result)
            print(name, result['macro_f1'], flush=True)
            if best is None or result['macro_f1'] > best[0]:
                best = result['macro_f1'], name, Pipeline([('tfidf', vec), ('classifier', clf)])
    _, name, pipe = best
    metrics = json.loads((reports/'metrics.json').read_text())
    audit = []
    for split, frame in [('train',train), ('validation',val), ('test',test)]:
        pred = pipe.predict(frame.processed_text)
        for lang in LANGS:
            mask = frame.language == lang
            audit.append(dict(split=split,language=lang,**stats(frame.harm_label[mask],pred[mask])))
    metrics.update(python_version=platform.python_version(), sklearn_version=sklearn.__version__,
                   model=name, validation_models=scores, test_overall=stats(test.harm_label,pred),
                   test_by_language=[{k:v for k,v in row.items() if k!='split'} for row in audit[-4:]],
                   training_seconds=round(time.time()-started,2), selection='Validation macro F1. w scales training log document frequency ratios.')
    print(name, metrics['test_overall'],flush=True)
    pd.DataFrame(audit).to_csv(reports/'classification_audit.csv',index=False)
    pd.DataFrame(metrics['test_by_language']).to_csv(reports/'language_metrics.csv',index=False)
    pd.DataFrame(scores).to_csv(reports/'baseline_comparison.csv',index=False)
    (reports/'metrics.json').write_text(json.dumps(metrics,indent=2))
    joblib.dump(pipe,ROOT/'models'/'binary.joblib',compress=3)
    from src.export_browser import export
    export()


if __name__ == '__main__':
    main()
