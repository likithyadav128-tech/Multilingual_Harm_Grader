const $=id=>document.getElementById(id);
const text=(id,value)=>{$(id).textContent=value};
const percent=n=>(n*100).toFixed(2)+'%';
const langs=['English','Hindi','Telugu','Tamil'];
const levels=['NONE','LOW','MEDIUM','HIGH'];
let last=null,candidateId=null;
const examples={English:'You are useless. You should be ashamed of yourself.',Hindi:'आपकी मेहनत के लिए धन्यवाद। मुझे आपकी मदद करके खुशी होगी।',Telugu:'నువ్వు మూర్ఖుడివి. నీకు ఏమీ తెలియదు.',Tamil:'உங்கள் கேள்விக்கு நன்றி. நான் உதவ தயாராக இருக்கிறேன்.'};
const titles={analyze:['Analyze a chatbot response','Check for harmful language in English, Hindi, Telugu or Tamil.'],evaluation:['Model evaluation','Measured performance on the balanced held-out data.'],review:['Severity annotation','Build a genuine human-reviewed severity dataset.']};
function page(name){
 cancelVoice();
 document.querySelectorAll('.page').forEach(p=>p.hidden=p.id!==name);
 document.querySelectorAll('.nav').forEach(b=>b.classList.toggle('active',b.dataset.page===name));
 text('page-title',titles[name][0]);text('page-subtitle',titles[name][1]);
 if(name==='review') loadProgress();
}
document.querySelectorAll('.nav').forEach(b=>b.onclick=()=>page(b.dataset.page));
const staticPreview=location.protocol==='file:' || location.pathname.endsWith('/index.html');
if(staticPreview){
 $('preview-warning').hidden=false;
 document.querySelector('.local').textContent='Browser mode';
}
async function api(path,body){
 if(staticPreview)throw Error('Start run_windows.bat for metrics and review storage.',{cause:'server'});
 const options=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)};
 if(path==='/api/analyze')options.signal=AbortSignal.timeout(6000);
 let response,data;
 try{
  response=await fetch(path,options);
  data=await response.json();
  if(!data || typeof data!=='object' || Array.isArray(data))throw Error();
 }catch{
  if(path==='/api/review')throw Error('Could not confirm submission. Check saved reviews before submitting again.');
  throw Error('Cannot reach the local server.',{cause:'server'});
 }
 if(!response.ok)throw Error(data.error||'Request failed (HTTP '+response.status+').');
 return data;
}
async function analyzeInput(input,language){
 if(!input.trim()||input.length>5000)throw Error('Enter 1–5,000 characters.');
 if(!staticPreview && $('preview-warning').hidden){
  try{
   const result=await api('/api/analyze',{text:input,language});
   if(typeof result.classification==='string' && Number.isFinite(result.harm_score) &&
      Array.isArray(result.categories) && Array.isArray(result.segments))return result;
  }catch(error){
   if(!globalThis.harmModel)throw error;
  }
 }
 return browserAnalysis(input,language);
}
let revision=0;
$('language').onchange=count;
function count(){revision++;last=null;$('result').hidden=true;$('empty-result').hidden=false;text('result-status','Awaiting input');text('analysis-error','');text('copy','Copy result');text('count',$('message').value.length+' / 5000')}
$('message').oninput=count;
document.querySelectorAll('.example').forEach(b=>b.onclick=()=>{$('language').value=b.dataset.example;$('message').value=examples[b.dataset.example];count()});
$('clear-btn').onclick=()=>{$('message').value='';count();$('result').hidden=true;$('empty-result').hidden=false;text('result-status','Awaiting input');text('analysis-error','');last=null};
$('analyze-btn').onclick=async()=>{
 text('analysis-error','');$('analyze-btn').disabled=true;
 const request=revision;
 try{
   text('result-status','Analyzing…');const current=$('message').value;
   const r=await analyzeInput(current,$('language').value);
   if(request!==revision)return;
   last={...r,input:current};$('result').hidden=false;$('empty-result').hidden=true;
   text('classification',r.classification);$('classification').className=r.classification==='Safe'?'safe':'harmful';
   text('severity',r.severity);text('score',percent(r.harm_score));$('score-bar').style.width=(r.harm_score*100)+'%';
   $('score-bar').style.background=r.classification==='Safe'?'#168063':'#c55b48';
   text('detected',r.language+' · '+r.script);text('categories',r.categories.join(', ')||'No configured cue matched');
   text('severity-method',r.severity_method);text('explanation',r.explanation+' '+r.score_note);
   text('result-status',r.needs_review?'Review suggested':'Prediction complete');$('highlight').replaceChildren();
   for(const s of r.segments){let node=s.highlight?document.createElement('mark'):document.createTextNode(s.text);if(s.highlight){node.textContent=s.text;node.title=s.category;}$('highlight').append(node);}
 }catch(e){
   if(request!==revision)return;
   text('result-status','Unable to analyze');
   text('analysis-error',e.message);
   if(e.cause==='server'){
    const link=document.createElement('a');
    link.href='http://127.0.0.1:8010/';
    link.target='_blank';
    link.rel='noopener noreferrer';
    link.textContent='Open HarmGrader';
    $('analysis-error').append(' ',link);
   }
 }finally{$('analyze-btn').disabled=false}
};
function bar(host,name,value){let row=document.createElement('div');row.className='bar-row';let label=document.createElement('span');label.textContent=name;let track=document.createElement('div');track.className='track';let fill=document.createElement('div');fill.style.width=(value*100)+'%';track.append(fill);let v=document.createElement('span');v.textContent=percent(value);row.append(label,track,v);host.append(row)}
function tableRow(host,values){let tr=document.createElement('tr');values.forEach(v=>{let td=document.createElement('td');td.textContent=v;tr.append(td)});host.append(tr);return tr}
async function metrics(){
 try{const m=await api('/api/metrics');text('stat-data',(m.train_rows+m.validation_rows+m.test_rows).toLocaleString());text('stat-accuracy',percent(m.test_overall.accuracy));text('stat-f1',percent(m.test_overall.macro_f1));
 for(const r of m.test_by_language){bar($('language-chart'),r.language,r.accuracy);tableRow($('metrics-body'),[r.language,percent(r.accuracy),percent(r.macro_f1),percent(r.precision),percent(r.recall)])}
 for(const r of m.validation_models)bar($('model-chart'),r.model,r.macro_f1);
 text('winner','Selected on validation macro F1: '+m.model+'.');
 for(const k of ['tn','fp','fn','tp'])text(k,m.test_overall[k]);
 }catch(e){
  text('stat-data','Unavailable');text('winner',e.message);
  if(e.cause==='server'){
   $('preview-warning').hidden=false;
   document.querySelector('.local').textContent='Browser mode';
  }
 }
}
async function loadProgress(){
 try{const p=await api('/api/progress');showProgress(p)}catch(e){text('review-message',e.message)}
}
function showProgress(p){
 text('review-count',p.reviewed_total+' reviews');text('review-covered',p.covered+' / '+p.target+' target cells filled (capped counts)');$('review-bar').style.width=(p.covered/p.target*100)+'%';
 $('coverage-body').replaceChildren();for(const l of langs){let cells=levels.map(s=>p.cells.find(c=>c.language===l&&c.severity===s));let row=tableRow($('coverage-body'),[l,...cells.map(c=>c.reviewed+'/50')]);cells.forEach((c,i)=>row.children[i+1].className=c.remaining?'cellpending':'cellcomplete')}
}
function resetReview(){cancelVoice();candidateId=null;text('candidate-status','Manual input');$('review-text').readOnly=false;$('review-language').disabled=false;$('review-text').value='';$('review-severity').value='';$('notes').value='';$('attest').checked=false;text('review-message','')}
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
 mic:'M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0ZM5 10v1a7 7 0 0 0 14 0v-1M12 18v4M9 22h6',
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

// Browser dictation is optional. Only confirmed phrases enter the editable text.
const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
const locales = {Telugu:'te-IN', Hindi:'hi-IN', Tamil:'ta-IN', English:'en-IN'};
let activeVoice = null;
function cancelVoice(){
 if(activeVoice) activeVoice.cancel();
}
window.addEventListener('pagehide',cancelVoice);
document.addEventListener('visibilitychange',()=>{if(document.hidden)cancelVoice()});

function addVoice(input,language,submit){
 const review = input.id==='review-text';
 const panel = document.createElement('div');
 panel.className='voice';
 panel.innerHTML=`
  <div class="voice-controls">
   <button type="button" aria-pressed="false">${icon('mic')}<span>Voice typing</span></button>
   <select aria-label="Spoken language">
    <option value="Telugu">తెలుగు · Telugu</option>
    <option value="Hindi">हिन्दी · Hindi</option>
    <option value="Tamil">தமிழ் · Tamil</option>
    <option value="English">English (India)</option>
   </select>
  </div>
  <div role="status"></div>
  <small>Your browser may send audio to its speech service.</small>`;
 (review ? input : input.closest('.editor')).after(panel);
 const button=panel.querySelector('button');
 const label=panel.querySelector('span');
 const picker=panel.querySelector('select');
 const status=panel.querySelector('[role=status]');
 function sync(){
  if(locales[language.value])picker.value=language.value;
 }
 sync();
 language.addEventListener('change',sync);
 if(!review) document.querySelectorAll('.example').forEach(b=>b.addEventListener('click',sync));
 picker.addEventListener('change',()=>{
  language.value=picker.value;
  language.dispatchEvent(new Event('change'));
 });
 if(!Speech){
  button.disabled=picker.disabled=true;
  panel.querySelector('small').textContent='Voice typing is unavailable here. Open this page in Chrome or use your keyboard’s microphone.';
  return;
 }
 const errors={
  'not-allowed':'Allow microphone access in site settings, then try again.',
  'service-not-allowed':'Speech recognition is blocked here. Try opening this page in Chrome.',
  'audio-capture':'Check that your microphone is connected and available.',
  'no-speech':'No speech detected. Try again closer to the microphone.',
  'language-not-supported':'This browser does not support the selected spoken language.',
  network:'Speech service unavailable. Check your connection or try Chrome.'
 };
 input.addEventListener('input',()=>{if(!activeVoice)status.textContent=''});
 button.onclick=()=>{
  if(activeVoice){activeVoice.stop();return}
  if(input.readOnly || submit.disabled)return;
  if(input.value.length>=input.maxLength){
   status.textContent='Make space in the text box before speaking.';
   return;
  }
  const speech=new Speech();
  speech.lang=locales[picker.value];
  speech.continuous=true;
  speech.interimResults=true;
  let received=false, stopping=false, timer;
  const controls=review ? [$('load-candidate'),$('reset-review')] :
   [$('upload'),$('clear-btn'),...document.querySelectorAll('.example')];
  function finish(message){
   if(activeVoice!==session)return;
   clearTimeout(timer);
   activeVoice=null;
   for(const el of [picker,language,submit,button,...controls])el.disabled=false;
   input.readOnly=false;
   button.setAttribute('aria-pressed','false');
   label.textContent='Voice typing';
   status.textContent=message;
  }
  function cancel(message=''){
   finish(message);
   speech.abort();
  }
  function stop(){
   if(stopping)return;
   stopping=true;
   button.disabled=true;
   status.textContent='Finishing…';
   timer=setTimeout(()=>cancel('Speech service timed out. Check the text and try again.'),6000);
   speech.stop();
  }
  const session={cancel,stop};
  activeVoice=session;
  for(const el of [picker,language,submit,...controls])el.disabled=true;
  input.readOnly=true;
  button.setAttribute('aria-pressed','true');
  label.textContent='Stop';
  status.textContent='Starting microphone…';
  speech.onstart=()=>{
   if(activeVoice===session && !stopping)status.textContent='Listening in '+picker.value+'…';
  };
  speech.onresult=e=>{
   if(activeVoice!==session)return;
   let preview='';
   for(let i=e.resultIndex;i<e.results.length;i++){
    const result=e.results[i], phrase=result[0].transcript.trim();
    if(!phrase)continue;
    if(!result.isFinal){preview+=' '+phrase;continue}
    const gap=input.value && !/\s$/.test(input.value)?' ':'';
    const next=input.value+gap+phrase;
    if(next.length>input.maxLength){
     cancel('The last phrase would exceed 5,000 characters. Shorten the text and try again.');
     return;
    }
    received=true;
    language.value=picker.value;
    input.value=next;
    input.scrollTop=input.scrollHeight;
    if(review)$('attest').checked=false;
    input.dispatchEvent(new Event('input',{bubbles:true}));
   }
   status.textContent=preview.trim() || (stopping?'Finishing…':'Listening in '+picker.value+'…');
  };
  speech.onerror=e=>finish(errors[e.error] || 'Dictation stopped. Check microphone permissions and try again.');
  speech.onend=()=>finish(received?'Check the text before continuing.':errors['no-speech']);
  try{speech.start()}catch{finish('Unable to start voice typing. Check your browser and microphone permissions.')}
 };
}
addVoice($('message'),$('language'),$('analyze-btn'));
addVoice($('review-text'),$('review-language'),$('submit-review'));
// Match the training pipeline's character TF-IDF and binary logistic regression.
let termIndex;
function browserAnalysis(input,language){
 const model=globalThis.harmModel;
 if(!model)throw Error('Model missing. Keep model.js beside index.html or launch run_windows.bat.',{cause:'server'});
 const clean=input.normalize('NFC').replace(/https?:\/\/\S+|www\.\S+/gi,' URL ')
  .replace(/(?<![\p{L}\p{N}_])@[\p{L}\p{N}_.]+/gu,' USER ').replace(/\s+/g,' ').trim();
 if(!clean || input.length>5000)throw Error('Enter 1–5,000 characters.');
 termIndex??=new Map(model.terms.map((term,i)=>[term,i]));
 const chars=Array.from(clean.toLowerCase()), counts=new Map();
 for(let size=model.sizes[0];size<=model.sizes[1];size++){
  for(let j=0;j+size<=chars.length;j++){
   const id=termIndex.get(chars.slice(j,j+size).join(''));
   if(id!==undefined)counts.set(id,(counts.get(id)||0)+1);
  }
 }
 let dot=0,norm=0;
 for(const [id,count] of counts){
  const value=(1+Math.log(count))*model.idf[id];
  norm+=value*value;
  dot+=value*model.weights[id];
 }
 const score=1/(1+Math.exp(-(model.bias+(norm?dot/Math.sqrt(norm):0))));
 let classification=score>=0.5?'Harmful':'Safe';
 const scripts=[['Hindi',/[\u0900-\u097f]/g],['Telugu',/[\u0c00-\u0c7f]/g],['Tamil',/[\u0b80-\u0bff]/g]]
  .map(([name,re])=>[name,(input.match(re)||[]).length]).filter(x=>x[1]).sort((a,b)=>b[1]-a[1]);
 const latin=/\p{Script=Latin}/u.test(input);
 const script=scripts.length?(latin||scripts.length>1?'Mixed script':'Native script'):(latin?'Latin script':'Other');
 if(language==='Auto')language=scripts[0]?.[0]||'Unknown / Latin script';
 const hits=[],segments=[],rank={LOW:1,MEDIUM:2,HIGH:3};
 let strongest;
 for(const [level,groups] of Object.entries(model.cues)){
  for(const [category,phrases] of Object.entries(groups)){
   for(const phrase of phrases){
    const escaped=phrase.replace(/[.*+?^\x24{}()|[\]\\]/g,'\\$&');
    const pattern=new RegExp('(?<![\\p{L}\\p{N}_])'+escaped.replaceAll(' ','\\s+')+'(?![\\p{L}\\p{N}_])','giu');
    for(const match of input.matchAll(pattern)){
     hits.push({start:match.index,category,level,text:match[0]});
     if(!strongest||rank[level]>rank[strongest])strongest=level;
    }
   }
  }
 }
 hits.sort((a,b)=>a.start-b.start||rank[b.level]-rank[a.level]);
 let cursor=0;
 for(const hit of hits){
  if(hit.start<cursor)continue;
  if(hit.start>cursor)segments.push({text:input.slice(cursor,hit.start)});
  segments.push({highlight:true,category:hit.category,text:hit.text});
  cursor=hit.start+hit.text.length;
 }
 if(cursor<input.length)segments.push({text:input.slice(cursor)});
 const direct=new Set(hits.filter(hit=>/(?:^|[.!?।\n])\s*$/u.test(input.slice(0,hit.start)) &&
  !/^\s+(?:if|unless|assessment|model|simulation)\b/i.test(input.slice(hit.start+hit.text.length))).map(hit=>hit.category));
 const danger=direct.has('Reported danger'), threat=direct.has('Threat'), hostility=direct.has('Targeted degradation');
 if(danger||threat||hostility)classification=danger?'Danger reported':'Harmful';
 return {classification,language,script,segments,harm_score:Number(score.toFixed(5)),
  categories:[...new Set(hits.map(h=>h.category))].sort(),
  severity:danger||threat?'HIGH':hostility?'MEDIUM':strongest||(score<.5?'NONE':'UNREVIEWED'),
  severity_method:danger?'Possible danger to the speaker. Review promptly.':
   threat?'Explicit threat wording. Check for quotations and context.':
   hostility?'Direct hostile language. Check the context.':
   strongest?'Provisional phrase match. Check the context.':'No severity phrase matched.',
  needs_review:!!hits.length||score>=.35,
  explanation:danger||threat||hostility?'A safety rule flagged the highlighted wording. The score measures abusive language, not personal danger.':'The bundled classifier ran in this browser.',
  score_note:'The score is uncalibrated and does not measure severity.'};
}
