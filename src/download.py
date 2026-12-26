"""Download original sources; raw files are never edited."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import urllib.request, shutil, json, hashlib
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data'/'raw'
SOURCES={}
for lang in ('hindi','telugu','tamil'):
    for split,suffix in [('train','train'),('validation','val'),('test','test')]:
        SOURCES[f'{lang}_{split}.csv']=f'https://raw.githubusercontent.com/ShareChatAI/MACD/main/dataset/{lang}_{suffix}.csv'
for split in ('train','test'):
    SOURCES[f'english_{split}.csv']=f'https://huggingface.co/datasets/heegyu/toxic_conversations_balanced/resolve/main/{split}.csv'
def fetch(item):
    name,url=item
    dest=RAW/name
    if not dest.exists():
        tmp=dest.with_suffix('.part')
        try:
            with urllib.request.urlopen(url,timeout=90) as f, tmp.open('wb') as out:
                shutil.copyfileobj(f,out)
            tmp.replace(dest)
        finally:
            if tmp.exists(): tmp.unlink()
    return {'file':name,'url':url,'bytes':dest.stat().st_size,'sha256':hashlib.file_digest(dest.open('rb'),'sha256').hexdigest()}
def main():
    RAW.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as ex:
        results=list(ex.map(fetch,SOURCES.items()))
    (ROOT/'reports'/'download_manifest.json').write_text(json.dumps(results,indent=2))
    print('Downloaded/verified',len(results),'files.')
if __name__=='__main__': main()
