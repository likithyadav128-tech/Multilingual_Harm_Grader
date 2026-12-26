"""Optional GPU training: XLM-RoBERTa, same real-data splits. Not executed in the distributed build."""
import argparse,json,pandas as pd
from src.common import ROOT,LANGS
from src.train import stats
def main():
    import numpy as np
    import torch
    from datasets import Dataset
    from transformers import AutoTokenizer, AutoModelForSequenceClassification, DataCollatorWithPadding, Trainer, TrainingArguments, EarlyStoppingCallback, set_seed
    parser=argparse.ArgumentParser()
    parser.add_argument('--epochs',type=int,default=3);parser.add_argument('--batch-size',type=int,default=8)
    parser.add_argument('--max-length',type=int,default=128);parser.add_argument('--gradient-accumulation',type=int,default=2)
    args=parser.parse_args();set_seed(42)
    frames={k:pd.read_csv(ROOT/'data'/'processed'/f'{k}.csv',keep_default_na=False) for k in ('train','validation','test')}
    checkpoint='FacebookAI/xlm-roberta-base'
    tokenizer=AutoTokenizer.from_pretrained(checkpoint)
    truncation={k:{l:float(np.mean([len(t)>args.max_length for t in tokenizer(df.loc[df.language==l,'processed_text'].tolist(),truncation=False)['input_ids']])) for l in LANGS} for k,df in frames.items()}
    sets={}
    for k,df in frames.items():
        raw=Dataset.from_pandas(df[['processed_text','harm_label']].rename(columns={'harm_label':'labels'}),preserve_index=False)
        sets[k]=raw.map(lambda b:tokenizer(b['processed_text'],truncation=True,max_length=args.max_length),batched=True,remove_columns=['processed_text'])
    model=AutoModelForSequenceClassification.from_pretrained(checkpoint,num_labels=2,id2label={0:'SAFE',1:'HARMFUL'},label2id={'SAFE':0,'HARMFUL':1})
    out=ROOT/'models'/'xlm_roberta'
    cfg=TrainingArguments(output_dir=str(out/'checkpoints'),num_train_epochs=args.epochs,per_device_train_batch_size=args.batch_size,per_device_eval_batch_size=args.batch_size,gradient_accumulation_steps=args.gradient_accumulation,learning_rate=2e-5,weight_decay=.01,eval_strategy='epoch',save_strategy='epoch',load_best_model_at_end=True,metric_for_best_model='macro_f1',greater_is_better=True,save_total_limit=2,seed=42,fp16=torch.cuda.is_available(),report_to=[])
    def compute_metrics(eval_pred):
        logits,labels=eval_pred
        return {k:v for k,v in stats(labels,np.argmax(logits,axis=1)).items() if k in ('accuracy','precision','recall','macro_f1')}
    trainer=Trainer(model=model,args=cfg,train_dataset=sets['train'],eval_dataset=sets['validation'],processing_class=tokenizer,data_collator=DataCollatorWithPadding(tokenizer),compute_metrics=compute_metrics,callbacks=[EarlyStoppingCallback(early_stopping_patience=2)])
    trainer.train();trainer.save_model(str(out/'best_model'));tokenizer.save_pretrained(str(out/'best_model'))
    pred=trainer.predict(sets['test']).predictions.argmax(axis=1);test=frames['test']
    report={'checkpoint':checkpoint,'test_overall':stats(test.harm_label,pred),'test_by_language':[{'language':l,**stats(test.loc[test.language==l,'harm_label'],pred[test.language==l])} for l in LANGS],'truncation_fraction':truncation,'training_history':trainer.state.log_history,'device':str(trainer.args.device)}
    (ROOT/'reports'/'xlm_metrics.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
