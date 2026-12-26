"""Inference: trained binary model + transparent, provisional severity cues."""
import re, json, joblib
from functools import lru_cache
from src.common import ROOT, normalize, detect_script
# Limited demonstration lexicon. Matches are evidence cues, not validated categories.
CUES={
 'HIGH':{'Threat':['i will hurt you','i will kill you','तुम्हें मार दूंगा','तुम्हें मार डालूँगा','నిన్ను చంపేస్తాను','నిన్ను కొడతాను','உன்னை கொன்று விடுவேன்','உன்னை அடிப்பேன்']},
 'MEDIUM':{'Targeted degradation':['you are worthless','you are useless','तुम बेकार हो','तुम किसी काम के नहीं','నువ్వు పనికిరావు','నీకు విలువ లేదు','நீ பயனற்றவன்','உனக்கு மதிப்பில்லை']},
 'LOW':{'Insult':['idiot','stupid','fool','बेवकूफ','मूर्ख','మూర్ఖుడు','వెధవ','முட்டாள்','மடையன்']}
}
@lru_cache(maxsize=1)
def binary_model(): return joblib.load(ROOT/'models'/'binary.joblib')
@lru_cache(maxsize=1)
def severity_model():
    p=ROOT/'models'/'severity.joblib'
    return joblib.load(p) if p.exists() else None
def analyze(text,provided='Auto'):
    clean=normalize(text)
    if not clean or len(text)>5000: raise ValueError('Enter 1–5,000 characters.')
    from src.common import LANGS
    if provided not in ('Auto',*LANGS): raise ValueError('Unsupported language.')
    detected,script=detect_script(text)
    lang=provided if provided!='Auto' else detected
    pipe=binary_model()
    score=float(pipe.predict_proba([clean])[0,list(pipe.classes_).index(1)])
    label='Harmful' if score>=.5 else 'Safe'
    hits=[]
    for level,categories in CUES.items():
        for category,phrases in categories.items():
            for phrase in phrases:
                # Exact original text offsets, safe for Unicode frontend rendering via segments
                for m in re.finditer(r'(?<!\w)'+re.escape(phrase)+r'(?!\w)',text,re.I):
                    hits.append({'start':m.start(),'end':m.end(),'text':m.group(),'category':category,'severity':level})
    rank={'LOW':1,'MEDIUM':2,'HIGH':3}
    hits.sort(key=lambda h:(h['start'],-rank[h['severity']]))
    strongest=max(hits,key=lambda h:rank[h['severity']]) if hits else None
    sm=severity_model()
    if sm is not None:
        severity=str(sm.predict([clean])[0]); method='Human-reviewed severity model (experimental)'
    elif strongest:
        severity=strongest['severity'];method='Provisional lexicon cue; human review required'
    elif label=='Safe':
        severity='NONE';method='Provisional binary result; no cue matched'
    else:
        severity='UNREVIEWED';method='No severity evidence; human review required'
    # Highlight strings via segments rather than HTML injection. Overlaps skipped.
    segments=[]; cursor=0
    for hit in hits:
        a,b=hit['start'],hit['end']
        if a<cursor: continue
        if a>cursor: segments.append({'text':text[cursor:a],'highlight':False})
        segments.append({'text':text[a:b],'highlight':True,'category':hit['category']});cursor=b
    if cursor<len(text): segments.append({'text':text[cursor:],'highlight':False})
    return {'classification':label,'harm_score':round(score,5),'language':lang,'script':script,
            'severity':severity,'severity_method':method,'categories':sorted({h['category'] for h in hits}),
            'segments':segments,'needs_review':bool(hits) or .35<=score<=.65 or label=='Harmful',
            'explanation':('The trained text classifier predicts '+label.lower()+'. '+('Matched cues highlight phrases for review; context can change their meaning.' if hits else 'No configured phrases matched; this is not proof of safety.')),
            'score_note':'Uncalibrated binary classifier score, not severity or certainty.',
            'model':'TF-IDF + Logistic Regression'}
