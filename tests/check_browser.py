"""Verify both inference paths against the same test texts. Requires Node."""
import csv
import json
import subprocess
from src.common import ROOT
from src.inference import analyze


def main():
    with (ROOT/'data/processed/test.csv').open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    samples = [[r['text'],r['language']] for r in rows]
    samples.extend([[s,'Auto'] for s in ['i am in a threat','I will hurt you','I am not in danger',
                                         'नमस्ते','నేను ప్రమాదంలో ఉన్నాను','நான் ஆபத்தில் இருக்கிறேன்']])
    js = """
    require('./web/model.js');
    const fs=require('fs'),src=fs.readFileSync('web/app.js','utf8');
    const analyze=Function(src.slice(src.indexOf('let termIndex;'))+';return browserAnalysis')();
    console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(row=>{
      const r=analyze(...row);
      return [r.classification,r.harm_score,r.severity];
    })));
    """
    browser = json.loads(subprocess.check_output(['node','-e',js], cwd=ROOT,
                         input=json.dumps(samples).encode()))
    mismatches = []
    for i, ((text,lang), (label,score,severity)) in enumerate(zip(samples,browser,strict=True)):
        result = analyze(text,lang)
        if (result['classification'] != label or abs(score-result['harm_score']) > .000011
                or result['severity'] != severity):
            mismatches.append(i)
    print('Python/browser mismatches:',len(mismatches),'of',len(samples))
    assert not mismatches, mismatches[:10]
    print('Test decisions matching binary labels:',sum(
          pred[0] == ('Harmful' if int(r['harm_label']) else 'Safe') for r,pred in zip(rows,browser)))
    print('Screenshot case:',browser[len(rows)])


if __name__ == '__main__':
    main()
