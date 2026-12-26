import csv,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src.common import ROOT,LANGS,normalize,detect_script,duplicate_key
from src.inference import analyze
from src import reviews
class ProjectTests(unittest.TestCase):
    def test_language_and_normalization(self):
        for lang,phrase in [('Hindi','नमस्ते'),('Telugu','నమస్కారం'),('Tamil','வணக்கம்')]:
            self.assertEqual(detect_script(phrase)[0],lang);self.assertEqual(normalize(phrase),phrase)
        self.assertIn('not',normalize('I am not angry 🙂'))
        self.assertEqual(duplicate_key(' Hello! '),duplicate_key('hello'))
    def test_real_model(self):
        for lang,phrase in zip(LANGS,['Hello there','आप कैसे हैं','మీరు ఎలా ఉన్నారు','நீங்கள் எப்படி இருக்கிறீர்கள்']):
            r=analyze(phrase,lang);self.assertIn(r['classification'],('Safe','Harmful'));self.assertTrue(0<=r['harm_score']<=1);self.assertEqual(r['language'],lang)
        r=analyze('You are an idiot.','English')
        self.assertIn('Insult',r['categories'])
        self.assertTrue(any(s['highlight'] for s in r['segments']))
        with self.assertRaises(ValueError):analyze('','Auto')
    def test_dataset_balance(self):
        import pandas as pd
        sets=[]
        for split,n in [('train',4000),('validation',500),('test',500)]:
            df=pd.read_csv(ROOT/'data'/'processed'/f'{split}.csv')
            counts=df.groupby(['language','harm_label']).size()
            self.assertEqual(len(counts),8);self.assertTrue((counts==n).all())
            self.assertEqual(len(df),df.id.nunique());sets.append(set(df.id))
        self.assertFalse(sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2])
        q=pd.read_csv(ROOT/'data'/'processed'/'severity_queue.csv')
        self.assertEqual(len(q),1600);self.assertTrue((q.annotation_status=='PENDING').all())
        self.assertTrue(q.final_severity.isna().all());self.assertFalse(set(q.id)&(sets[1]|sets[2]))
    def test_metrics(self):
        m=json.loads((ROOT/'reports'/'metrics.json').read_text())
        cm=m['test_overall'];self.assertEqual(cm['rows'],4000)
        self.assertAlmostEqual(cm['accuracy'],(cm['tn']+cm['tp'])/cm['rows'])
    def test_review_ledger(self):
        # Fixture uses temporary DB only; never represented as real human data.
        with tempfile.TemporaryDirectory() as d, patch.object(reviews,'DB',Path(d)/'fixture.sqlite3'):
            self.assertEqual(reviews.progress()['reviewed_total'],0)
            candidate=reviews.next_candidate('Tamil');self.assertEqual(candidate['language'],'Tamil')
            payload={'text':'Test fixture, not a human review','language':'English','severity':'NONE','annotator_id':'TEST','attest':False}
            with self.assertRaises(ValueError):reviews.save_review(payload)
            payload['attest']=True;reviews.save_review(payload)
            self.assertEqual(reviews.progress()['reviewed_total'],1);self.assertIn('TEST',reviews.export_csv())
            with self.assertRaises(ValueError):reviews.save_review(payload)
if __name__=='__main__': unittest.main()
