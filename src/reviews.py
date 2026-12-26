"""Local human review ledger. No automatic or simulated human annotation."""
from contextlib import closing
import sqlite3,csv,hashlib
from datetime import datetime,timezone
from src.common import ROOT, LANGS, LEVELS, duplicate_key
DB=ROOT/'data'/'reviews.sqlite3'
def connect():
    DB.parent.mkdir(exist_ok=True)
    con=sqlite3.connect(DB,timeout=15);con.row_factory=sqlite3.Row
    con.execute('CREATE TABLE IF NOT EXISTS reviews(id TEXT PRIMARY KEY,text TEXT NOT NULL,language TEXT NOT NULL,final_severity TEXT NOT NULL,annotator_id TEXT NOT NULL,review_timestamp TEXT NOT NULL,notes TEXT NOT NULL,source_dataset TEXT NOT NULL)')
    return con
def progress():
    with closing(connect()) as con, con:
        rows=con.execute('SELECT language,final_severity,count(*) n FROM reviews GROUP BY language,final_severity').fetchall()
    counts={(r['language'],r['final_severity']):r['n'] for r in rows}
    cells=[{'language':l,'severity':s,'reviewed':counts.get((l,s),0),'target':50,'remaining':max(0,50-counts.get((l,s),0))} for l in LANGS for s in LEVELS]
    return {'reviewed_total':sum(counts.values()),'target':800,'covered':sum(min(50,c['reviewed']) for c in cells),'cells':cells,'ready':all(c['remaining']==0 for c in cells)}
def next_candidate(language):
    if language not in ('Any',*LANGS): raise ValueError('Invalid language')
    path=ROOT/'data'/'processed'/'severity_queue.csv'
    if not path.exists(): return None
    with closing(connect()) as con, con: done={x[0] for x in con.execute('SELECT id FROM reviews')}
    with path.open(encoding='utf-8',newline='') as f:
        for r in csv.DictReader(f):
            if r['id'] not in done and (language=='Any' or r['language']==language):
                return {k:r[k] for k in ('id','text','language','source_dataset')}
    return None
def save_review(payload):
    if payload.get('attest') is not True: raise ValueError('Confirm you personally reviewed the text.')
    text=str(payload.get('text','')).strip();language=payload.get('language');severity=payload.get('severity')
    annotator=str(payload.get('annotator_id','')).strip(); notes=str(payload.get('notes','')).strip()
    if not text or len(text)>5000 or language not in LANGS or severity not in LEVELS or not annotator or len(annotator)>80 or len(notes)>1000:
        raise ValueError('Text, valid language, severity, and annotator ID are required.')
    source='Manual input'; rid=hashlib.sha256((language+'\0'+text).encode()).hexdigest()[:24]
    candidate=payload.get('candidate_id')
    if candidate:
        path=ROOT/'data'/'processed'/'severity_queue.csv'
        if not path.exists(): raise ValueError('Candidate queue unavailable.')
        with path.open(encoding='utf-8',newline='') as f:
            original=next((x for x in csv.DictReader(f) if x['id']==candidate),None)
        if not original or original['text'].strip()!=text or original['language']!=language: raise ValueError('Candidate has changed. Reload it.')
        rid=candidate; source=original['source_dataset']
    with closing(connect()) as con, con:
        try:
            key=duplicate_key(text)
            if not key or any(duplicate_key(r[0])==key for r in con.execute('SELECT text FROM reviews')): raise ValueError('This text has already been reviewed or is empty after normalization.')
            con.execute('INSERT INTO reviews VALUES (?,?,?,?,?,?,?,?)',(rid,text,language,severity,annotator,datetime.now(timezone.utc).isoformat(),notes,source))
        except sqlite3.IntegrityError: raise ValueError('This candidate has already been reviewed.')
    return progress()
def export_csv():
    import io
    with closing(connect()) as con, con:
        rows=con.execute('SELECT * FROM reviews ORDER BY review_timestamp').fetchall()
    out=io.StringIO();cols=['id','text','language','final_severity','annotation_status','annotator_id','review_timestamp','notes','source_dataset']
    writer=csv.DictWriter(out,fieldnames=cols);writer.writeheader()
    for row in rows:
        record={**dict(row),'annotation_status':'HUMAN_REVIEWED'}
        # Make spreadsheet export safe from formula injection; the SQLite source retains exact text.
        writer.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for k,v in record.items()})
    return out.getvalue()
