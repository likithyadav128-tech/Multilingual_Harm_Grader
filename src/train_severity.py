"""Train only after the actual human-reviewed pilot target has been met."""
import json,joblib,pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report,confusion_matrix
from src.common import ROOT,LANGS,LEVELS,normalize,duplicate_key
from src.reviews import connect,progress
def main():
    status=progress()
    if not status['ready']:
        raise SystemExit(f"Not ready: {status['covered']}/800 target coverage. No severity model trained.")
    with connect() as con: df=pd.read_sql_query('SELECT * FROM reviews',con)
    df['key']=df.text.map(duplicate_key)
    # Reject duplicates or contradictory review records rather than leaking across splits.
    if df.key.duplicated().any(): raise SystemExit('Duplicate text found; resolve before training.')
    df['stratum']=df.language+'|'+df.final_severity
    train,held=train_test_split(df,test_size=.2,stratify=df.stratum,random_state=42)
    val,test=train_test_split(held,test_size=.5,stratify=held.stratum,random_state=42)
    # Keep evaluation distinct. Pilot performance is not production certification.
    candidates=[]
    for c in (.5,1,4):
        pipe=Pipeline([('tfidf',TfidfVectorizer(analyzer='char',ngram_range=(2,5),min_df=2,sublinear_tf=True,max_features=60000)),('classifier',LogisticRegression(C=c,max_iter=500,class_weight='balanced',random_state=42))])
        pipe.fit(train.text.map(normalize),train.final_severity)
        rep=classification_report(val.final_severity,pipe.predict(val.text.map(normalize)),labels=list(LEVELS),output_dict=True,zero_division=0)
        candidates.append((rep['macro avg']['f1-score'],c,pipe))
    _,c,pipe=max(candidates,key=lambda x:x[0]);pred=pipe.predict(test.text.map(normalize))
    result={'reviewed_rows':len(df),'train_rows':len(train),'validation_rows':len(val),'test_rows':len(test),'C':c,'overall':classification_report(test.final_severity,pred,labels=list(LEVELS),output_dict=True,zero_division=0),'confusion_matrix':confusion_matrix(test.final_severity,pred,labels=list(LEVELS)).tolist(),'labels':LEVELS,'per_language':{},'warning':'Small human-reviewed pilot; independent chatbot-response evaluation is still required.'}
    for lang in LANGS:
        mask=test.language==lang
        result['per_language'][lang]=classification_report(test.loc[mask,'final_severity'],pred[mask],labels=list(LEVELS),output_dict=True,zero_division=0)
    joblib.dump(pipe,ROOT/'models'/'severity.joblib',compress=3)
    (ROOT/'reports'/'severity_metrics.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=='__main__': main()
