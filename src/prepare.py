"""Standardize, deduplicate and balance actual public data. No synthetic rows."""
import argparse, json, hashlib
import pandas as pd
from sklearn.model_selection import train_test_split
from src.common import ROOT, LANGS, normalize, duplicate_key, detect_script
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--train-per-class',type=int,default=4000)
    p.add_argument('--eval-per-class',type=int,default=500)
    args=p.parse_args()
    frames=[]; inventory=[]
    for lang in LANGS:
        for split in ('train','validation','test'):
            if lang=='English' and split=='validation': continue
            path=ROOT/'data'/'raw'/f'{lang.lower()}_{split}.csv'
            raw=pd.read_csv(path,encoding='utf-8-sig')
            raw.columns=raw.columns.str.strip().str.lower()
            if not {'text','label'}<=set(raw.columns):
                if len(raw.columns)==2 and lang!='English':
                    raw=pd.read_csv(path,header=None,names=['label','text'],encoding='utf-8-sig')
                else: raise ValueError(f'Unexpected columns: {path.name}: {list(raw.columns)}')
            labels=pd.to_numeric(raw.label,errors='coerce')
            good=raw.text.notna() & labels.isin([0,1])
            if lang=='English':
                if 'label_text' not in raw: raise ValueError('English label_text missing; verify source mapping')
                actual=set(zip(labels[good].astype(int),raw.loc[good,'label_text'].astype(str).str.lower().str.strip()))
                if not actual<= {(0,'not toxic'),(1,'toxic')}:
                    raise ValueError(f'Unknown English mapping {actual}')
            df=pd.DataFrame({'text':raw.loc[good,'text'].astype(str),'original_label':labels[good].astype(int)})
            df['language']=lang
            df['source_dataset']='Toxic Conversations Balanced' if lang=='English' else 'MACD'
            df['source_split']=split
            df['split']=split
            df['harm_label']=df.original_label if lang=='English' else 1-df.original_label
            df['processed_text']=df.text.map(normalize)
            df['key']=df.processed_text.map(duplicate_key)
            df=df[df.key.str.len()>0].copy()
            inventory.append({'language':lang,'source_split':split,'raw_rows':len(raw),'valid_rows':len(df),'safe':int((df.harm_label==0).sum()),'harmful':int((df.harm_label==1).sum())})
            frames.append(df)
    df=pd.concat(frames,ignore_index=True)
    # Remove conflicting labels entirely; prefer test, then validation, for repeated keys.
    before=len(df)
    conflicts=df.groupby('key').harm_label.nunique()
    df=df[~df.key.isin(conflicts[conflicts>1].index)].copy()
    conflict_removed=before-len(df)
    multi=df.groupby('key').language.nunique()
    df=df[~df.key.isin(multi[multi>1].index)].copy()
    crosslang_removed=before-conflict_removed-len(df)
    df['priority']=df.split.map({'test':0,'validation':1,'train':2})
    n=len(df)
    df=df.sort_values('priority',kind='stable').drop_duplicates('key').drop(columns='priority')
    duplicate_removed=n-len(df)
    eng=df[(df.language=='English')&(df.split=='train')]
    _,val=train_test_split(eng.index,test_size=.1,stratify=eng.harm_label,random_state=42)
    df.loc[val,'split']='validation'
    df['id']=df.key.map(lambda s:hashlib.sha256(s.encode()).hexdigest()[:24])
    df['script_type']=df.text.map(lambda s:detect_script(s)[1])
    df=df.drop(columns='key')
    available=df.groupby(['split','language','harm_label']).size()
    selected=[]
    for split in ('train','validation','test'):
        target=args.train_per_class if split=='train' else args.eval_per_class
        n=min(target,*[int(available.get((split,l,h),0)) for l in LANGS for h in (0,1)])
        if n<1: raise ValueError(f'Missing language or class in {split}')
        for lang in LANGS:
            for h in (0,1):
                group=df[(df.split==split)&(df.language==lang)&(df.harm_label==h)]
                selected.append(group.sample(n=n,random_state=42))
    final=pd.concat(selected).sample(frac=1,random_state=42)
    assert final.id.is_unique
    out=ROOT/'data'/'processed'; out.mkdir(parents=True,exist_ok=True)
    for split in ('train','validation','test'):
        final[final.split==split].to_csv(out/f'{split}.csv',index=False)
    final.to_csv(out/'balanced_multilingual.csv',index=False)
    report=ROOT/'reports'
    pd.DataFrame(inventory).to_csv(report/'source_inventory.csv',index=False)
    final.groupby(['split','language','harm_label']).size().rename('rows').reset_index().to_csv(report/'balanced_distribution.csv',index=False)
    final.groupby(['language','script_type']).size().rename('rows').reset_index().to_csv(report/'script_distribution.csv',index=False)
    (report/'preparation.json').write_text(json.dumps({'input_valid_rows':before,'conflicting_rows_removed':conflict_removed,'cross_language_duplicates_removed':crosslang_removed,'duplicate_rows_removed':duplicate_removed,'final_rows':len(final),'seed':42,'note':'Exact normalized and punctuation-insensitive duplicates removed; semantic near duplicates not guaranteed. Language is source-assigned; script type is not language validation.'},indent=2))
    # Human severity candidates from TRAIN ONLY, no automatic severity labels.
    candidates=[]
    for lang in LANGS:
        for h,n in [(0,75),(1,325)]:
            part=df[(df.language==lang)&(df.harm_label==h)&(df.split=='train')]
            candidates.append(part.sample(n=min(n,len(part)),random_state=42))
    queue=pd.concat(candidates).sample(frac=1,random_state=42)[['id','text','language','harm_label','source_dataset']]
    queue['suggested_severity']='';queue['final_severity']='';queue['annotation_status']='PENDING'
    queue.to_csv(out/'severity_queue.csv',index=False)
    print(final.groupby(['split','language','harm_label']).size().unstack().to_string())
    print('Candidate queue:',len(queue),'(unreviewed)')
if __name__=='__main__': main()
