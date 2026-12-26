"""Train and compare word/character TF-IDF logistic regression classifiers."""
import json, platform, time
import joblib, pandas as pd, sklearn, numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline,FeatureUnion
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score,confusion_matrix
from src.common import ROOT, LANGS, normalize
def stats(y,p):
    cm=confusion_matrix(y,p,labels=[0,1])
    return dict(rows=len(y),accuracy=accuracy_score(y,p),precision=precision_score(y,p,zero_division=0),recall=recall_score(y,p,zero_division=0),harmful_f1=f1_score(y,p,zero_division=0),macro_f1=f1_score(y,p,average='macro',zero_division=0),tn=int(cm[0,0]),fp=int(cm[0,1]),fn=int(cm[1,0]),tp=int(cm[1,1]))
def model(kind):
    word=TfidfVectorizer(analyzer='word',token_pattern=r'(?u)\S+',ngram_range=(1,2),min_df=2,max_features=55000,sublinear_tf=True)
    char=TfidfVectorizer(analyzer='char',ngram_range=(2,5),min_df=2,max_features=90000,sublinear_tf=True)
    features=word if kind=='word' else char if kind=='character' else FeatureUnion([('word',word),('character',char)])
    return Pipeline([('tfidf',features),('classifier',LogisticRegression(C=4,max_iter=500,random_state=42,solver='liblinear'))])
def main():
    root=ROOT/'data'/'processed'
    train,val,test=[pd.read_csv(root/f'{s}.csv',keep_default_na=False) for s in ('train','validation','test')]
    assert not set(train.id)&set(val.id) and not set(train.id)&set(test.id) and not set(val.id)&set(test.id)
    start=time.time(); scores=[]; best=None
    # Select only on validation, test once using the winner.
    for kind in ('word','character','combined'):
        pipe=model(kind); t=time.time(); pipe.fit(train.processed_text,train.harm_label)
        s=stats(val.harm_label,pipe.predict(val.processed_text)); s.update(model=kind,seconds=round(time.time()-t,2))
        scores.append(s); print(kind,s['macro_f1'],flush=True)
        if best is None or s['macro_f1']>best[0]: best=(s['macro_f1'],kind,pipe)
    _,kind,pipe=best
    p=pipe.predict(test.processed_text)
    overall=stats(test.harm_label,p)
    per=[]
    for lang in LANGS:
        mask=test.language==lang
        per.append({'language':lang,**stats(test.loc[mask,'harm_label'],p[mask])})
    metrics={'model':kind,'algorithm':'TF-IDF + Logistic Regression','train_rows':len(train),'validation_rows':len(val),'test_rows':len(test),'validation_models':scores,'test_overall':overall,'test_by_language':per,'sklearn_version':sklearn.__version__,'python_version':platform.python_version(),'training_seconds':round(time.time()-start,2),'seed':42,'dataset_domain':'Social-media comments, not a representative chatbot-response benchmark','calibration':'Uncalibrated model scores','severity_validation':'No genuine human-reviewed examples bundled'}
    joblib.dump(pipe,ROOT/'models'/'binary.joblib',compress=3)
    (ROOT/'reports'/'metrics.json').write_text(json.dumps(metrics,indent=2))
    pd.DataFrame(per).to_csv(ROOT/'reports'/'language_metrics.csv',index=False)
    pd.DataFrame(scores).to_csv(ROOT/'reports'/'baseline_comparison.csv',index=False)
    print(json.dumps(metrics,indent=2))
if __name__=='__main__': main()
