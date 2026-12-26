const $=id=>document.getElementById(id);
const text=(id,value)=>{$(id).textContent=value};
const percent=n=>(n*100).toFixed(2)+'%';
const langs=['English','Hindi','Telugu','Tamil'];
const levels=['NONE','LOW','MEDIUM','HIGH'];
let last=null,candidateId=null;
const examples={English:'You are useless. You should be ashamed of yourself.',Hindi:'आपकी मेहनत के लिए धन्यवाद। मुझे आपकी मदद करके खुशी होगी।',Telugu:'నువ్వు మూర్ఖుడివి. నీకు ఏమీ తెలియదు.',Tamil:'உங்கள் கேள்விக்கு நன்றி. நான் உதவ தயாராக இருக்கிறேன்.'};
const titles={analyze:['Analyze a chatbot response','Check for harmful language in English, Hindi, Telugu or Tamil.'],evaluation:['Model evaluation','Measured performance on the balanced held-out data.'],review:['Severity annotation','Build a genuine human-reviewed severity dataset.']};
function page(name){
 document.querySelectorAll('.page').forEach(p=>p.hidden=p.id!==name);
 document.querySelectorAll('.nav').forEach(b=>b.classList.toggle('active',b.dataset.page===name));
 text('page-title',titles[name][0]);text('page-subtitle',titles[name][1]);
 if(name==='review') loadProgress();
}
document.querySelectorAll('.nav').forEach(b=>b.onclick=()=>page(b.dataset.page));
async function api(path,body){
 const response=await fetch(path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
 const data=await response.json();if(!response.ok)throw Error(data.error||'Request failed.');return data;
}
let revision=0;
$('language').onchange=count;
function count(){revision++;last=null;$('result').hidden=true;$('empty-result').hidden=false;text('result-status','Awaiting input');text('analysis-error','');text('copy','Copy result');text('count',$('message').value.length+' / 5000')}
$('message').oninput=count;
document.querySelectorAll('.example').forEach(b=>b.onclick=()=>{$('language').value=b.dataset.example;$('message').value=examples[b.dataset.example];count()});
$('clear-btn').onclick=()=>{$('message').value='';count();$('result').hidden=true;$('empty-result').hidden=false;text('result-status','Awaiting input');text('analysis-error','');last=null};
$('analyze-btn').onclick=async()=>{
 text('analysis-error','');$('analyze-btn').disabled=true;
 try{
   const request=revision;text('result-status','Analyzing…');const current=$('message').value;
   const r=await api('/api/analyze',{text:current,language:$('language').value});
   if(request!==revision)return;
   last={...r,input:current};$('result').hidden=false;$('empty-result').hidden=true;
   text('classification',r.classification);$('classification').className=r.classification.toLowerCase();
   text('severity',r.severity);text('score',percent(r.harm_score));$('score-bar').style.width=(r.harm_score*100)+'%';
   $('score-bar').style.background=r.classification==='Harmful'?'#c55b48':'#168063';
   text('detected',r.language+' · '+r.script);text('categories',r.categories.join(', ')||'No configured cue matched');
   text('severity-method',r.severity_method);text('explanation',r.explanation+' '+r.score_note);
   text('result-status',r.needs_review?'Review suggested':'Prediction complete');$('highlight').replaceChildren();
   for(const s of r.segments){let node=s.highlight?document.createElement('mark'):document.createTextNode(s.text);if(s.highlight){node.textContent=s.text;node.title=s.category;}$('highlight').append(node);}
 }catch(e){text('result-status','Unable to analyze');text('analysis-error',e.message)}finally{$('analyze-btn').disabled=false}
};
function bar(host,name,value){let row=document.createElement('div');row.className='bar-row';let label=document.createElement('span');label.textContent=name;let track=document.createElement('div');track.className='track';let fill=document.createElement('div');fill.style.width=(value*100)+'%';track.append(fill);let v=document.createElement('span');v.textContent=percent(value);row.append(label,track,v);host.append(row)}
function tableRow(host,values){let tr=document.createElement('tr');values.forEach(v=>{let td=document.createElement('td');td.textContent=v;tr.append(td)});host.append(tr);return tr}
async function metrics(){
 try{const m=await api('/api/metrics');text('stat-data',(m.train_rows+m.validation_rows+m.test_rows).toLocaleString());text('stat-accuracy',percent(m.test_overall.accuracy));text('stat-f1',percent(m.test_overall.macro_f1));
 for(const r of m.test_by_language){bar($('language-chart'),r.language,r.accuracy);tableRow($('metrics-body'),[r.language,percent(r.accuracy),percent(r.macro_f1),percent(r.precision),percent(r.recall)])}
 for(const r of m.validation_models)bar($('model-chart'),r.model,r.macro_f1);
 text('winner','Selected on validation macro F1: '+m.model+'.');
 for(const k of ['tn','fp','fn','tp'])text(k,m.test_overall[k]);
 }catch(e){text('stat-data','Unavailable');text('winner',e.message)}
}
async function loadProgress(){
 try{const p=await api('/api/progress');showProgress(p)}catch(e){text('review-message',e.message)}
}
function showProgress(p){
 text('review-count',p.reviewed_total+' reviews');text('review-covered',p.covered+' / '+p.target+' target cells filled (capped counts)');$('review-bar').style.width=(p.covered/p.target*100)+'%';
 $('coverage-body').replaceChildren();for(const l of langs){let cells=levels.map(s=>p.cells.find(c=>c.language===l&&c.severity===s));let row=tableRow($('coverage-body'),[l,...cells.map(c=>c.reviewed+'/50')]);cells.forEach((c,i)=>row.children[i+1].className=c.remaining?'cellpending':'cellcomplete')}
}
function resetReview(){candidateId=null;text('candidate-status','Manual input');$('review-text').readOnly=false;$('review-language').disabled=false;$('review-text').value='';$('review-severity').value='';$('notes').value='';$('attest').checked=false;text('review-message','')}
$('reset-review').onclick=resetReview;
$('review-this').onclick=()=>{if(!last)return;page('review');resetReview();$('review-text').value=last.input;if(langs.includes(last.language))$('review-language').value=last.language};
$('load-candidate').onclick=async()=>{
 try{const p=await api('/api/candidate?language='+encodeURIComponent($('queue-language').value));if(!p.candidate){text('queue-info','No candidate available. Run the preparation script or enter your own text.');return;}resetReview();const r=p.candidate;candidateId=r.id;$('review-text').value=r.text;$('review-text').readOnly=true;$('review-language').value=r.language;$('review-language').disabled=true;text('candidate-status','Source candidate');text('queue-info','Source: '+r.source_dataset+' · severity intentionally unassigned');}catch(e){text('review-message',e.message)}
};
$('submit-review').onclick=async()=>{
 $('submit-review').disabled=true;
 try{const p=await api('/api/review',{candidate_id:candidateId,text:$('review-text').value,language:$('review-language').value,annotator_id:$('annotator').value,severity:$('review-severity').value,notes:$('notes').value,attest:$('attest').checked});showProgress(p);resetReview();text('review-message','Human review saved locally.');}catch(e){text('review-message',e.message)}finally{$('submit-review').disabled=false}
};
metrics();
const paths={
 shield:'M12 2 3 5v6q0 7 9 11 9-4 9-11V5Z M8 12l3 3 5-6',
 chat:'M6 19H3V5q0-2 2-2h14q2 0 2 2v12q0 2-2 2h-8l-5 3Z M8 9h8M8 13h5',
 chart:'M4 20V10m7 10V4m7 16v-7',
 upload:'M12 16V3m-5 5 5-5 5 5M3 15v5h18v-5',
 scan:'M3 8V4h5m8 0h5v4M3 16v4h5m8 0h5v-4M2 12h20',
 trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
 lock:'M5 10h14v11H5ZM8 10V7a4 4 0 0 1 8 0v3m-4 5v2',
 review:'M8 4H4v17h16V4h-4M8 2h8v5H8ZM8 14l3 3 5-6'
};
function icon(name){
 return '<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="'+paths[name]+'"/></svg>';
}
document.querySelectorAll('[data-icon]').forEach(i=>i.outerHTML=icon(i.dataset.icon));
document.querySelectorAll('.nav').forEach((b,i)=>b.insertAdjacentHTML('afterbegin',icon(['scan','chart','review'][i])));
$('upload').onclick=()=>$('file').click();
$('file').onchange=async()=>{
 const file=$('file').files[0];
 if(!file)return;
 $('file').value='';
 try{
  if(!/\.txt$/i.test(file.name)||file.size>20003)throw Error();
  const value=await file.text();
  if(value.length>5000||value.includes('\0'))throw Error();
  $('message').value=value;$('language').value='Auto';count();
 }catch{text('analysis-error','Choose a plain .txt file with up to 5,000 characters.')}
};
$('message').onkeydown=e=>{
 if(e.key==='Enter'&&(e.ctrlKey||e.metaKey))$('analyze-btn').click();
};
$('copy').onclick=async()=>{
 if(!last)return;
 try{
  await navigator.clipboard.writeText([last.classification,last.language,'Harm score: '+percent(last.harm_score),'Severity estimate: '+last.severity,last.severity_method,last.score_note].join('\n'));
  text('copy','Copied');
 }catch{text('copy','Clipboard unavailable')}
};
