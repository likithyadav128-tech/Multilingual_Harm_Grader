import re, unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
LANGS=('English','Hindi','Telugu','Tamil')
LEVELS=('NONE','LOW','MEDIUM','HIGH')
def normalize(text):
    text=unicodedata.normalize('NFC',str(text))
    text=re.sub(r'https?://[^\s]+|www\.[^\s]+',' URL ',text,flags=re.I)
    text=re.sub(r'(?<!\w)@[\w.]+',' USER ',text)
    return re.sub(r'\s+',' ',text).strip()
def duplicate_key(text):
    # punctuation-insensitive key; retains letters, marks, numbers, symbols
    return ''.join(c for c in normalize(text).casefold() if c.isalnum() or unicodedata.category(c)[0] in 'MS')
def detect_script(text):
    ranges={'Hindi':(0x0900,0x097f),'Telugu':(0x0c00,0x0c7f),'Tamil':(0x0b80,0x0bff)}
    counts={k:sum(a<=ord(c)<=b for c in text) for k,(a,b) in ranges.items()}
    latin=sum('LATIN' in unicodedata.name(c,'') for c in text)
    if max(counts.values(),default=0):
        dominant=max(counts,key=counts.get)
        return dominant, 'Mixed script' if latin or sum(v>0 for v in counts.values())>1 else 'Native script'
    return 'Unknown / Latin script', 'Latin script' if latin else 'Other'
