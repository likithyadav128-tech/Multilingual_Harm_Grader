"""CLI for a locally trained XLM-RoBERTa checkpoint."""
import argparse,json
from src.common import ROOT,normalize
def main():
    import torch
    from transformers import AutoTokenizer,AutoModelForSequenceClassification
    p=argparse.ArgumentParser();p.add_argument('text');p.add_argument('--max-length',type=int,default=128);a=p.parse_args()
    path=ROOT/'models'/'xlm_roberta'/'best_model'
    if not path.exists(): raise SystemExit('Train the optional transformer first.')
    tok=AutoTokenizer.from_pretrained(path);model=AutoModelForSequenceClassification.from_pretrained(path);model.eval()
    with torch.no_grad(): score=float(torch.softmax(model(**tok(normalize(a.text),truncation=True,max_length=a.max_length,return_tensors='pt')).logits,dim=-1)[0,1])
    print(json.dumps({'classification':'Harmful' if score>=.5 else 'Safe','harm_score':score,'note':'Uncalibrated score'},indent=2))
if __name__=='__main__':main()
