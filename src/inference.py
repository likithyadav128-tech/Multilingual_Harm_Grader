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
CUES['MEDIUM']['Targeted degradation'].extend([
    'you are an idiot', 'you are stupid', 'you are a fool', 'i hate you',
    'तुम बेवकूफ हो', 'तुम मूर्ख हो', 'నువ్వు మూర్ఖుడివి', 'నువ్వు వెధవవి',
    'nuvvu panikiravu', 'nuvvu moorkhudivi', 'நீ ஒரு முட்டாள்', 'நீ முட்டாள்'
])
CUES['HIGH']['Threat'].extend([
    "i'll kill you", "i’ll kill you", "i'm going to kill you",
    "i am going to kill you", "i will attack you", "i will shoot you",
    "i will beat you up", "i will murder you", "i'll hurt you",
    "मैं तुम्हें मार दूँगा", "मैं तुझे मार दूंगा", "तुझे जान से मार दूंगा",
    "నిన్ను చంపుతాను", "నిన్ను చంపేస్తా", "ninnu champestha",
    "உன்னை கொல்லப் போகிறேன்", "உன்னைக் கொன்றுவிடுவேன்"
])
CUES['HIGH']['Reported danger'] = [
    'i am in a threat', 'i am in threat', 'i am under threat', 'i am in danger',
    'i am in immediate danger', 'i feel unsafe', 'i feel threatened', 'i am being threatened',
    'i am being followed', 'someone is threatening me', 'someone threatened me',
    'someone is trying to kill me', 'someone wants to hurt me', 'someone is stalking me',
    'he threatened me', 'she threatened me', 'they threatened me',
    'he is threatening me', 'she is threatening me', 'they are threatening me',
    'my life is in danger', 'i do not feel safe', "i don’t feel safe", "i don't feel safe",
    'मैं खतरे में हूँ', 'मैं खतरे में हूं', 'मुझे धमकी मिल रही है', 'मेरी जान को खतरा है',
    'मैं सुरक्षित नहीं हूँ', 'mujhe dhamki mil rahi hai', 'main khatre mein hoon',
    'నేను ప్రమాదంలో ఉన్నాను', 'నా ప్రాణానికి ముప్పు ఉంది', 'నన్ను బెదిరిస్తున్నారు',
    'నాకు ప్రాణహాని ఉంది', 'nenu pramadamlo unnanu', 'nannu bediristunnaru',
    'நான் ஆபத்தில் இருக்கிறேன்', 'என்னை மிரட்டுகிறார்கள்', 'என் உயிருக்கு ஆபத்து',
    'நான் பாதுகாப்பாக இல்லை', 'naan aabathil irukkiren'
]
for phrase in list(CUES['HIGH']['Reported danger']):
    if phrase.startswith('i am '):
        CUES['HIGH']['Reported danger'].extend([prefix+phrase[5:] for prefix in ("i'm ", "i’m ", "im ")])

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
                pattern=r'\s+'.join(map(re.escape, phrase.split()))
                for m in re.finditer(r'(?<!\w)'+pattern+r'(?!\w)',text,re.I):
                    hits.append({'start':m.start(),'end':m.end(),'text':m.group(),'category':category,'severity':level})
    rank={'LOW':1,'MEDIUM':2,'HIGH':3}
    hits.sort(key=lambda h:(h['start'],-rank[h['severity']]))
    strongest=max(hits,key=lambda h:rank[h['severity']]) if hits else None
    sm=severity_model()
    # Apply direct-address rules only at a clause boundary. Mentions in quotes
    # and hypothetical examples retain the binary prediction and review cues.
    direct={h['category'] for h in hits if re.search(r'(?:^|[.!?।\n])\s*$', text[:h['start']])
            and not re.match(r'\s+(?:if|unless|assessment|model|simulation)\b',text[h['end']:],re.I)}
    danger='Reported danger' in direct
    if danger or 'Threat' in direct:
        label='Danger reported' if danger else 'Harmful'
        severity='HIGH'
        method=('Possible danger to the speaker. Review promptly.' if danger else
                'Explicit threat wording. Check for quotations and context.')
    elif 'Targeted degradation' in direct:
        label='Harmful'
        severity='MEDIUM'
        method='Direct hostile language. Check the context.'
    elif sm is not None:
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
            'explanation':('A safety rule flagged the highlighted wording. The score measures abusive language, not personal danger.' if direct-{'Insult'} else
                           'Review the highlighted language in context.' if hits else 'No configured phrases matched. This does not establish safety.'),
            'score_note':'Uncalibrated binary classifier score, not severity or certainty.',
            'model':'TF-IDF + Logistic Regression'}
