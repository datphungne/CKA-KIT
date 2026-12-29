'use strict';
let course=null;
const state = { day:1, leftTab:'tasks', resourceTab:'pods', resources:null, status:null, markdown:'', socket:null, term:null, fit:null, jobId:null, jobTimer:null, checks:{}, hints:{}, reveal:{}, fallback:false, statusBusy:false, resourcesBusy:false, selection:0, jobDay:null, knowledge:{}, progress:{} };
const $ = id => document.getElementById(id);
const workspace = {day:1, questions:{}, flags:{}, width:38, font:14};
state.details={};state.switching=false;state.actionPending=false;state.jobResolve=null;
function labBusy(){return !!state.jobId||state.actionPending||state.switching;}
function daySpec(day=state.day){return course.days.find(item=>item.day===day);}
function exerciseCount(day=state.day){return daySpec(day).exerciseCount;}
const pad = n => String(n).padStart(2,'0');
function isChapter(day=state.day){return daySpec(day).kind==='chapter';}
function unitLabel(day=state.day){return isChapter(day)?`Chương ${daySpec(day).chapter}`:`Day ${pad(day)}`;}
function exerciseLabel(id){return isChapter()?`${daySpec(state.day).chapter}.${id.split('.')[1]}`:id;}
function passedCount(day){return Object.keys(state.progress).filter(id=>id.startsWith(pad(day)+'.')).length;}
async function refreshProgress(){try{state.progress=(await request('/api/progress')).passed||{};}catch(error){toast(`Could not load progress: ${error.message}`,true);return;}renderDayNav();if(state.markdown)renderTasks();}
function renderKnowledge(task){const html=task&&state.knowledge[task.id];$('knowledgeLabel').textContent=task?`${exerciseLabel(task.id)} · ${task.title}`:'';$('knowledgeBody').innerHTML=html||'<div class="empty-message">Bài này chưa có phần kiến thức.</div>';document.querySelector('[data-left-tab="knowledge"]').classList.toggle('hidden',!Object.keys(state.knowledge).length);}
function toggleLibrary(open){if(vscodeLayout()){$('sidebar').inert=false;$('sidebar').classList.remove('open');$('drawerBackdrop').classList.add('hidden');return;}const wasOpen=$('sidebar').classList.contains('open');$('sidebar').classList.toggle('open',open);$('sidebar').inert=!open;$('drawerBackdrop').classList.toggle('hidden',!open);$('menuButton').setAttribute('aria-expanded',String(open));if(open)$('closeLibrary').focus();else if(wasOpen)$('menuButton').focus();}
function chooseQuestion(index){const count=tasksFromMarkdown(state.markdown).length;if(!count)return;const previous=ns();workspace.questions[state.day]=Math.max(0,Math.min(count-1,index));showTab('tasks');renderTasks();$('questionScroll').scrollTop=0;$('knowledgePanel').scrollTop=0;$('namespaceLabel').textContent=`Namespace: ${ns()}`;if(previous!==ns()){state.resources=null;refreshResources();}}
function resizePanels(width){workspace.width=Math.max(28,Math.min(60,width));document.documentElement.style.setProperty('--question-width',workspace.width+'%');$('panelDivider').setAttribute('aria-valuenow',String(Math.round(workspace.width)));}
function vscodeLayout(){return document.documentElement.dataset.layout==='vscode';}
function terminalLook(){return vscodeLayout()
  ?{fontFamily:'"Cascadia Code", Consolas, "Liberation Mono", monospace',theme:{background:'#181818',foreground:'#cccccc',cursor:'#aeafad',selectionBackground:'#264f78',black:'#000000',red:'#f48771',green:'#89d185',yellow:'#dcdcaa',blue:'#569cd6',magenta:'#c586c0',cyan:'#4ec9b0',white:'#cccccc'}}
  :{fontFamily:'Consolas, "Liberation Mono", monospace',theme:{background:'#16151e',foreground:'#ded7e8',cursor:'#ba9dea',selectionBackground:'#57416d',black:'#10182a',red:'#f17e90',green:'#62d5a3',yellow:'#dbbf78',blue:'#7eaefc',magenta:'#bca9ff',cyan:'#59d4e7',white:'#e6eefc'}};}
function resizePanel(height){const max=$('workspace').clientHeight-120;document.documentElement.style.setProperty('--panel-height',Math.max(120,Math.min(max,height))+'px');fitTerminal();}
function changeFont(delta){workspace.font=Math.max(10,Math.min(22,workspace.font+delta));if(state.term){state.term.options.fontSize=workspace.font;fitTerminal();}}
function focusTerminal(expand){document.body.classList.toggle('terminal-focus',expand);$('focusTerminal').setAttribute('aria-pressed',String(expand));$('focusTerminal').setAttribute('aria-label',expand?'Restore split view':'Expand terminal');if(expand)state.term?.focus();}
const escapeHTML = s => String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const timeout = ms => new Promise(resolve => setTimeout(resolve,ms));
async function request(url, opts){ const r = await fetch(url, opts); let json; try{json=await r.json()}catch{json={detail:`HTTP ${r.status}`}} if(!r.ok) throw new Error(json.detail||`HTTP ${r.status}`); return json; }
function toast(message, error=false){const e=document.createElement('div');e.className=`toast ${error?'error':''}`;e.textContent=message;$('toastArea').append(e);setTimeout(()=>e.remove(),4500)}
function linkify(s){return escapeHTML(s).replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>');}
function formatTask(s){const lines=s.split('\n');let insideCode=false,html='';for(const line of lines){if(line.startsWith('```')){html+=insideCode?'</code></pre>':'<pre><code>';insideCode=!insideCode;continue}if(insideCode){html+=escapeHTML(line)+'\n';continue}if(/^\s*$/.test(line))continue;if(line.startsWith('**Workspace:**')){html+=`<p class="task-workspace"><strong>Workspace</strong><br>${linkify(line.slice(14))}</p>`;continue}if(line.startsWith('**Pass when:**')){html+=`<p><span class="verify-label">✓ PASS WHEN</span> ${linkify(line.slice(14))}</p>`;continue}if(line.startsWith('**Check yourself:**')){html+='<p class="verify-label">SELF-CHECK</p>';continue}if(line.startsWith('**Your mission:**')){html+=`<p>${linkify(line.slice(17))}</p>`;continue}html+=`<p>${linkify(line.replace(/^[-*] /,''))}</p>`}return html}
function tasksFromMarkdown(md){const parts=md.split(/(?=^## Exercise\s+\d{2}\.\d+\s+—\s+)/m).slice(1);return parts.map((part,i)=>{const lines=part.split('\n');const titleLine=lines.shift();const m=titleLine.match(/## Exercise\s+(\d{2}\.\d+)\s+—\s+(.+?)(?:\s+\((\d+) min\))?\s*$/);let body=lines.join('\n').split(/^## /m)[0];return {id:m?.[1]||`${state.day}.${i+1}`,title:m?.[2]||'Exercise',min:m?.[3]||'',body}})}
function renderDayNav(){const nav=$('dayList'),group=d=>d.kind==='chapter'?'LỘ TRÌNH':d.day>course.bootcampDays?'TOPIC LABS':'BOOTCAMP · DAYS 01–14';const order=['LỘ TRÌNH','BOOTCAMP · DAYS 01–14','TOPIC LABS'];let last='';nav.innerHTML=[...course.days].sort((a,b)=>order.indexOf(group(a))-order.indexOf(group(b))).map(d=>{const {day,title,exerciseCount:count}=d,passed=passedCount(day),head=group(d)!==last?`<div class="side-group"><span>${last=group(d)}</span></div>`:'';return `${head}<button class="day ${state.day===day?'active':''}" data-day="${day}" title="${passed}/${count} bài đã đạt"><span class="day-number">${d.kind==='chapter'?'C'+d.chapter:pad(day)}</span><span class="day-name">${escapeHTML(title)}</span>${passed>=count?'<span class="day-check">✓</span>':`<span class="day-count">${passed}/${count}</span>`}</button>`}).join('');nav.querySelectorAll('[data-day]').forEach(btn=>btn.addEventListener('click',()=>selectDay(Number(btn.dataset.day))))}
function helpBlock(task){const help=state.hints[task.id];if(!help)return '';const level=state.reveal[`${state.day}:${task.id}`]||0;const docs=help.docs.map(d=>`<li><a href="${escapeHTML(d.url)}" target="_blank" rel="noopener noreferrer">${escapeHTML(d.title)}</a> <span class="doc-host">${escapeHTML(new URL(d.url).hostname)}</span></li>`).join('');return `<div class="task-help" data-task="${escapeHTML(task.id)}"><div class="help-actions"><button class="help-btn ${level>=1?'on':''}" data-level="1" aria-expanded="${level>=1}">💡 ${level>=1?'Hide hint':'Hint'}</button><button class="help-btn solution ${level>=2?'on':''}" data-level="2" aria-expanded="${level>=2}">🔑 ${level>=2?'Hide solution':'Solution'}</button>${help.automated?'<span class="help-tag" title="This solution is run against the grader in automated tests">verified</span>':''}</div>${level>=1?`<div class="hint-body"><div class="help-caption">Docs you may open in the exam</div><ul class="doc-links">${docs}</ul><p>${linkify(help.hint)}</p></div>`:''}${level>=2?`<div class="solution-body"><div class="help-caption">Reference solution <button class="copy-btn" data-copy>Copy</button></div><pre><code>${escapeHTML(help.solution)}</code></pre></div>`:''}</div>`}
function parseGrading(output,day){const results={},details={};let rows=[];for(const line of output.split('\n')){const row=line.match(/^\s*\[(OK|MISS)\]\s+(.*)$/);if(row){rows.push({ok:row[1]==='OK',label:row[2].trim()});continue}const m=line.match(/\[(PASS|FAIL|MANUAL)\]\s+(\d{2})\.(\d+)/);if(!m)continue;if(Number(m[2])===day){results[Number(m[3])]=m[1];if(rows.length)details[Number(m[3])]=rows}rows=[]}return {results,details}}
function checklist(rows){return rows?`<ul class="check-list" aria-label="Requirements">${rows.map(r=>`<li class="${r.ok?'ok':'miss'}">${r.ok?'✓':'✗'} ${escapeHTML(r.label)}</li>`).join('')}</ul>`:''}
function renderTasks(){
  const list=tasksFromMarkdown(state.markdown),checks=state.checks[state.day]||{};if(!list.length)renderKnowledge(null);
  $('previousQuestion').disabled=!list.length;$('nextQuestion').disabled=!list.length;$('flagQuestion').disabled=!list.length;
  if(!list.length){$('taskList').innerHTML='<div class="empty-message">No tasks available for this day.</div>';$('questionNav').innerHTML='';$('questionCount').textContent='—';renderProgress();return;}
  const i=Math.max(0,Math.min(list.length-1,workspace.questions[state.day]||0)),task=list[i],result=checks[i+1],flagged=!!workspace.flags[`${state.day}:${task.id}`];renderKnowledge(task);
  $('questionNav').innerHTML=list.map((t,n)=>{const mark=!!workspace.flags[`${state.day}:${t.id}`],status=checks[n+1],earned=!!state.progress[t.id];return `<button class="question-number ${earned?'earned':''} ${n===i?'active':''} ${status?status.toLowerCase():''} ${mark?'flagged':''}" data-question="${n}" aria-label="Question ${n+1}${status?', '+status:''}${earned?', đã đạt trước đó':''}${mark?', marked for review':''}" ${n===i?'aria-current="step"':''}><span class="q-num">${n+1}</span><span class="q-title">${escapeHTML(exerciseLabel(t.id))} ${escapeHTML(t.title)}</span></button>`}).join('');
  $('questionLabel').textContent='QUESTION '+String(i+1).padStart(2,'0');$('questionCount').textContent=`${i+1} of ${list.length}`;
  $('previousQuestion').disabled=i===0;$('nextQuestion').disabled=i===list.length-1;
  $('flagQuestion').setAttribute('aria-pressed',String(flagged));$('flagQuestion').textContent=flagged?'⚑ Marked for review':'⚑ Mark for review';
  $('taskList').innerHTML=`<article class="task ${result==='PASS'?'complete':''}"><div class="task-head"><span class="task-id">${escapeHTML(exerciseLabel(task.id))}</span><div class="task-name">${escapeHTML(task.title)}</div>${result?`<span class="task-result ${result.toLowerCase()}">${result}</span>`:`<span class="task-time">${task.min?'◷ '+task.min+' min':''}</span>`}</div>${result?checklist(state.details[state.day]?.[i+1]):''}<div class="task-details">${formatTask(task.body)}</div>${helpBlock(task)}</article>`;renderProgress();
}
function onHelpClick(e){const btn=e.target.closest('.help-btn,.copy-btn');if(!btn)return;const box=btn.closest('.task-help');const key=`${state.day}:${box.dataset.task}`;if(btn.classList.contains('copy-btn')){const text=state.hints[box.dataset.task]?.solution||'';navigator.clipboard.writeText(text).then(()=>toast('Solution copied. Paste it into the terminal when you are ready.'),()=>toast('Copy failed — select the text manually.',true));return}const want=Number(btn.dataset.level),current=state.reveal[key]||0;state.reveal[key]=current>=want?want-1:want;renderTasks()}
function renderProgress(){const results=state.checks[state.day]||{},passed=Object.values(results).filter(x=>x==='PASS').length,manual=Object.values(results).filter(x=>x==='MANUAL').length,count=exerciseCount();$('metricProgress').innerHTML=`${passed}<span class="metric-suffix"> / ${count}</span>`;$('progressFill').style.width=(passed/count*100)+'%';$('metricProgressDesc').textContent=manual?`${manual} task(s) need manual review`:`Checks all ${count} tasks`;}
function setConnected(ready,exists){$('sidebarDot').className='dot '+(ready?'ok':'bad');$('topDot').className='live-dot '+(ready?'ok':'bad');$('sidebarState').textContent=ready?'kind-cka-14d is online':'Cluster offline';$('connectionText').textContent=ready?'kind-cka-14d · Ready':(exists?'kind-cka-14d · Offline':'No cluster');$('metricCluster').textContent=ready?'Healthy':(exists?'Offline':'Not Created');$('metricCluster').className='metric-value '+(ready?'status-good':'status-bad');$('metricClusterDesc').textContent=ready?'API server responding':exists?'Check Docker / kind':'Create a cluster to begin';$('setupBtn').textContent=exists?'↻ Prepare Lab':'＋ Create Cluster';}
async function refreshStatus(){
  if(state.statusBusy)return;state.statusBusy=true;
  try{
    const s=await request('/api/status');state.status=s;setConnected(s.ready,s.clusterExists);
    if(s.ready&&s.readyNodes<s.nodes){$('metricCluster').textContent='Degraded';$('metricCluster').className='metric-value status-warn';$('metricClusterDesc').textContent=`API up · ${s.nodes-s.readyNodes} node(s) NotReady`;}
    $('metricNodes').textContent=s.ready?s.readyNodes+'/'+s.nodes:'—';
    $('metricNodesDesc').textContent=s.ready?'Kubernetes nodes Ready':'1 control plane · 2 workers';
    $('setupBtn').disabled=labBusy();
    $('setupBtn').textContent=s.clusterExists?'Start Lab':'Create cluster & start';
    $('verifyBtn').disabled=!s.ready||labBusy();
    $('cleanupBtn').disabled=!s.ready||labBusy();
    $('resetBtn').disabled=!s.ready||labBusy();
    const notice=$('workspaceNotice');notice.classList.toggle('error',!!s.error);
    notice.textContent=s.error||(!s.clusterExists?'Welcome to your local workspace. Select a day and start the lab. First launch creates a three-node Kubernetes cluster.':!s.ready?'Cluster is starting. Watch the action log for progress.':state.resources?.connected?'Workspace ready. Solve the exercises in the terminal, then verify your work.':`Cluster ready. Press Start Lab to seed ${unitLabel()}.`);
    if(!s.ready && state.socket){state.socket.close();state.socket=null;terminalOffline();}
    return s;
  }catch(e){state.status=null;setConnected(false,false);$('workspaceNotice').textContent='Console connection lost. Check that docker compose is running.';$('workspaceNotice').classList.add('error');}
  finally{state.statusBusy=false;}
}
async function refreshResources(){
  const day=state.day,selection=state.selection,targetNamespace=ns();
  if(state.resourcesBusy)return;state.resourcesBusy=true;
  try{
    const r=await request(`/api/resources/${day}?workshop=${usesWorkshop(day)}`);if(selection!==state.selection||targetNamespace!==ns())return;
    state.resources=r;
    const count=r.pods.filter(p=>p.status==='Running'&&p.ready.split('/')[0]===p.ready.split('/')[1]).length;
    $('metricPods').textContent=r.connected?count+'/'+r.pods.length:'?';
    $('metricPodsDesc').textContent=r.connected?`Ready Pods in ${ns()}`:'Kubernetes data unavailable';
    $('resourceUpdated').textContent=r.connected?'Updated '+new Date().toLocaleTimeString():'Disconnected';
    if(state.leftTab==='resources')renderResourceTable();if(state.leftTab==='events')renderEvents();
  }catch(e){if(selection===state.selection&&targetNamespace===ns()){state.resources={connected:false,error:e.message,pods:[],events:[]};$('resourceUpdated').textContent='Refresh failed';}}
  finally{state.resourcesBusy=false;}
}
function usesWorkshop(day=state.day){return !isChapter(day)&&(workspace.questions[day]||0)>=5;}
function ns(){return `cka-d${String(state.day).padStart(2,'0')}${usesWorkshop()?'-workshop':''}`}
function tableRow(cols){return `<tr>${cols.map(v=>`<td title="${escapeHTML(v)}">${escapeHTML(v)}</td>`).join('')}</tr>`}
function renderResourceTable(){if(!state.resources?.connected){$('resourceTable').innerHTML=`<div class="empty-message">${escapeHTML(state.resources?.error||'Waiting for Kubernetes. Start the lab to connect.')}</div>`;return}const list=state.resources?.[state.resourceTab]||[];let columns,rows;if(state.resourceTab==='pods'){columns=['Name','Status','Ready','Restarts','Node'];rows=list.map(v=>[v.name,v.status,v.ready,v.restarts,v.node])}else if(state.resourceTab==='deployments'){columns=['Name','Ready','Image'];rows=list.map(v=>[v.name,v.ready,v.image])}else if(state.resourceTab==='services'){columns=['Name','Type','Cluster IP','Ports'];rows=list.map(v=>[v.name,v.type,v.clusterIP,v.ports])}else{columns=['Node','Status','Role','Version'];rows=list.map(v=>[v.name,v.ready?'Ready':'NotReady',v.roles,v.version])}if(!rows.length){$('resourceTable').innerHTML='<div class="empty-message">No resources found. Prepare the lab first or use the terminal to create some.</div>';return}$('resourceTable').innerHTML=`<table class="res-table"><thead><tr>${columns.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.map(tableRow).join('')}</tbody></table>`}
function renderEvents(){if(!state.resources?.connected){$('eventList').innerHTML='<div class="empty-message">Events unavailable. Check the cluster connection.</div>';return}const ev=state.resources?.events||[];$('eventList').innerHTML=ev.length?ev.map(e=>`<article class="event"><div class="event-title"><span class="${e.type==='Warning'?'warn':''}">${escapeHTML(e.reason)}</span> · ${escapeHTML(e.name)}</div><div class="event-message">${escapeHTML(e.message)}</div><div class="event-foot">${escapeHTML(e.kind)} · ${escapeHTML(e.type)} · ${escapeHTML(e.time)}</div></article>`).join(''):'<div class="empty-message">No events in this namespace. Events will appear here as you work.</div>'}
function showTab(tab){state.leftTab=tab;document.querySelectorAll('[data-left-tab]').forEach(b=>b.classList.toggle('active',b.dataset.leftTab===tab));['knowledge','tasks','resources','events'].forEach(t=>$(t+'Panel').classList.toggle('hidden',t!==tab));if(tab==='resources')renderResourceTable();if(tab==='events')renderEvents();}
async function selectDay(day){
  if(labBusy()){toast('Wait for the current lab action to finish.');return;}
  if(state.day===day && state.markdown){toggleLibrary(false);return;}
  if(state.day!==day&&state.markdown&&state.status?.clusterExists!==false){
    state.switching=true;toggleLibrary(false);++state.selection;
    if(state.socket){state.socket.onclose=null;state.socket.close();state.socket=null;}
    terminalOffline();
    const ended=await runAction('switch-day',day);
    state.switching=false;
    if(!ended||ended.code!==0){toast('Could not end the previous lab. Resolve the error before switching days.',true);refreshStatus();return;}
    $('jobModal').classList.add('hidden');
  }
  const selection=++state.selection;state.day=day;state.markdown='';state.hints={};state.knowledge={};state.resources=null;
  renderDayNav();$('breadcrumb').textContent=unitLabel(day).toUpperCase();
  $('dayHeading').innerHTML=`${unitLabel(day)} <span class="dash">/</span> ${escapeHTML(daySpec(day).title)}`;
  $('daySubheading').textContent=isChapter(day)?`${exerciseCount(day)} bài · Đọc kiến thức → Làm bài → Check`:[10,12,14].includes(day)?'120-minute mock examination. Admin sections require manual review.':daySpec(day).manualCount?`${exerciseCount(day)} exercises · ${daySpec(day).manualCount} require manual review; follow each task’s workspace.`:day>course.bootcampDays?`${exerciseCount(day)} exercises · every task auto-graded`:`${exerciseCount(day)} exercises · Start the lab → Solve → Verify`;
  $('namespaceLabel').textContent=`Namespace: ${ns()}`;$('terminalContext').textContent=`kind-cka-14d · ${ns()}`;
  $('taskList').innerHTML='<div class="empty-message">Loading exercises…</div>';$('metricPods').textContent='?';
  showTab('tasks');toggleLibrary(false);focusTerminal(false);$('questionScroll').scrollTop=0;workspace.day=day;renderProgress();$('questionNav').innerHTML='';$('previousQuestion').disabled=true;$('nextQuestion').disabled=true;$('flagQuestion').disabled=true;
  if(state.socket){state.socket.onclose=null;state.socket.close();state.socket=null;}
  try{
    const dayData=await request(`/api/day/${day}`);if(selection!==state.selection)return;
    state.markdown=dayData.markdown;state.hints=dayData.hints||{};state.knowledge=dayData.knowledge||{};if(dayData.hintError)toast('Hints unavailable: '+dayData.hintError,true);renderTasks();if(isChapter(day))showTab('knowledge');refreshResources();
    if(state.status?.ready)connectTerminal();else terminalOffline();
  }catch(e){if(selection===state.selection){$('taskList').innerHTML='<div class="empty-message">Could not load this lab. Choose it again to retry.</div>';toast(e.message,true)}}
}
function showConfirm(title, description, callback){$('confirmTitle').textContent=title;$('confirmDescription').textContent=description;$('confirmModal').classList.remove('hidden');$('acceptConfirm').onclick=()=>{$('confirmModal').classList.add('hidden');callback()};$('acceptConfirm').textContent='Continue';$('cancelConfirm').focus();$('cancelConfirm').onclick=()=>{$('confirmModal').classList.add('hidden')}}
async function runAction(action,day=state.day,thenStart=false){
  if(state.jobId||state.actionPending||(state.switching&&action!=='switch-day')){toast('A lab action is already running.');return null;}
  state.actionPending=true;
  try{
    const req=await request('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,day})});
    state.jobId=req.id;state.jobDay=day;
    const completion=new Promise(resolve=>{state.jobResolve=resolve;});
    if(action!=='verify')$('jobModal').classList.remove('hidden');else{$('verifyBtn').disabled=true;$('verifyBtn').textContent='Checking…';}$('jobTitle').textContent=({'create-cluster':'Creating Kubernetes cluster','setup':`Starting ${unitLabel(day)}`,'verify':`Checking ${unitLabel(day)}`,'cleanup':`Cleaning ${unitLabel(day)}`,'switch-day':`Ending previous lab before ${unitLabel(day)}`,'doctor':'Diagnosing environment'})[action];
    $('jobOutput').textContent='';$('jobDone').disabled=true;$('jobState').textContent='Running…';
    refreshStatus();pollJob(req.id,action,day,thenStart);
    const job=await completion;
    if(action==='create-cluster'&&job.code===0&&thenStart){state.actionPending=false;return await runAction('setup',day);}
    return job;
  }catch(e){toast(e.message,true);return null;}
  finally{state.actionPending=false;refreshStatus();}
}
async function pollJob(id,action,day,thenStart=false){
  try{
    const job=await request(`/api/job/${id}`);if(state.jobId!==id)return;
    const e=$('jobOutput'),nearEnd=e.scrollTop+e.clientHeight>=e.scrollHeight-65;
    e.textContent=job.output||'Preparing…';if(nearEnd)e.scrollTop=e.scrollHeight;
    if(job.state!=='finished'){state.jobTimer=setTimeout(()=>pollJob(id,action,day,thenStart),900);return;}
    state.jobId=null;$('jobDone').disabled=false;
    const graded=action==='verify' && /Summary:/.test(job.output);
    $('jobState').textContent=graded?'Verification finished — review task results':job.code===0?'✓ Completed successfully':`Failed (exit ${job.code})`;
    $('jobState').style.color=job.code===0||graded?'#5cdaa8':'#ff9292';
    if(action==='verify'){
      $('verifyBtn').textContent='✓ Check lab';
      const {results,details}=parseGrading(job.output,day);
      if(Object.keys(results).length){state.checks[day]=results;state.details[day]=details;}
      if(action==='verify')refreshProgress();
      if(graded)toast(`${unitLabel(day)}: ${Object.values(results).filter(x=>x==='PASS').length}/${exerciseCount(day)} tasks passed. Results are shown on each question.`);
      else{$('jobModal').classList.remove('hidden');toast('Verification could not finish. Review the action log.',true);}
    }
    if(job.code===0&&['setup','cleanup'].includes(action)){delete state.checks[day];delete workspace.questions[day];for(const key of Object.keys(workspace.flags))if(key.startsWith(day+':'))delete workspace.flags[key];for(const key of Object.keys(state.reveal))if(key.startsWith(day+':'))delete state.reveal[key];if(state.day===day){$('questionScroll').scrollTop=0;if(action==='cleanup'){if(state.socket){state.socket.onclose=null;state.socket.close();state.socket=null;}terminalOffline();toast('Lab ended. Resources, answer files and session results cleared.');}}}
    if(action==='switch-day'&&job.code===0){state.checks={};state.reveal={};workspace.questions={};workspace.flags={};}
    renderTasks();renderDayNav();$('namespaceLabel').textContent=`Namespace: ${ns()}`;await refreshStatus();await refreshResources();
    if(job.code===0&&state.day===day&&(action==='setup'||(action==='create-cluster'&&!thenStart)))connectTerminal();
    const resolve=state.jobResolve;state.jobResolve=null;resolve?.(job);
  }catch(e){if(state.jobId!==id){const resolve=state.jobResolve;state.jobResolve=null;resolve?.({code:-1,output:e.message});toast(e.message,true);return;}state.jobTimer=setTimeout(()=>pollJob(id,action,day,thenStart),3000);$('jobState').textContent='Connection interrupted — retrying…';$('jobDone').disabled=false;}
}
function terminalOffline(){if(state.socket){const sock=state.socket;state.socket=null;sock.onclose=null;sock.close();}$('fallbackCommand').disabled=true;if(state.term){state.term.dispose();state.term=null}state.fit=null;$('fallback').classList.add('hidden');$('terminal').classList.remove('hidden');$('terminal').innerHTML='<div class="terminal-empty"><span class="empty-symbol">❯_</span><strong>Your terminal is ready when you are.</strong><p>Start this lab to connect to your Kubernetes environment. Your instructions stay right here.</p><button class="btn" id="terminalStart">Start Lab →</button></div>';$('terminalStart').onclick=()=>$('setupBtn').click();$('terminalState').textContent='DISCONNECTED';$('terminalState').dataset.connected='false';}
function fitTerminal(){
  if(state.fitFrame)return;
  state.fitFrame=requestAnimationFrame(()=>{
    state.fitFrame=null;
    const term=state.term,sock=state.socket;
    if(!term||!state.fit||!$('terminal').clientWidth||!$('terminal').clientHeight)return;
    state.fit.fit();
    const cols=Math.max(20,Math.min(term.cols,1000)),rows=Math.max(5,Math.min(term.rows,300));
    if(cols!==term.cols||rows!==term.rows)term.resize(cols,rows);
    const size=`${cols}:${rows}`;
    if(sock?.readyState===1&&state.lastTerminalSize!==size){
      sock.send(JSON.stringify({type:'resize',cols,rows}));state.lastTerminalSize=size;
    }
  });
}
function connectTerminal(){
  if(!state.status?.ready){terminalOffline();return;}
  if(state.socket){state.socket.onclose=null;state.socket.close();state.socket=null;}
  if(state.term){state.term.dispose();state.term=null;}
  state.lastTerminalSize=null;
  $('terminalState').textContent='CONNECTING';$('terminalState').dataset.connected='false';
  const terminalEl=$('terminal');terminalEl.innerHTML='';
  const hasXterm=window.Terminal&&window.FitAddon?.FitAddon;
  state.fallback=!hasXterm;$('fallback').classList.toggle('hidden',hasXterm);terminalEl.classList.toggle('hidden',!hasXterm);
  $('fallbackCommand').disabled=true;
  let term=null;
  if(hasXterm){
    term=new window.Terminal({disableStdin:true,cursorBlink:false,fontFamily:terminalLook().fontFamily,fontSize:workspace.font,lineHeight:1.45,theme:terminalLook().theme});
    state.term=term;state.fit=new window.FitAddon.FitAddon();term.loadAddon(state.fit);term.open(terminalEl);state.fit.fit();
    term.writeln('\x1b[36mStarting your lab terminal...\x1b[0m');
    term.onData(data=>{
      const sock=state.socket;
      if(state.term===term&&sock?.readyState===1&&sock.ckaReady)sock.send(JSON.stringify({type:'input',data}));
    });
  }else{$('fallbackOutput').textContent='Starting your lab terminal...\n';}
  const protocol=location.protocol==='https:'?'wss':'ws';
  const cols=Math.max(20,Math.min(term?.cols||110,1000)),rows=Math.max(5,Math.min(term?.rows||28,300));
  const sock=new WebSocket(`${protocol}://${location.host}/ws/terminal/${state.day}?cols=${cols}&rows=${rows}`);
  sock.binaryType='arraybuffer';sock.ckaReady=false;state.socket=sock;
  sock.onopen=()=>{if(state.socket===sock)fitTerminal();};
  sock.onmessage=e=>{
    if(state.socket!==sock)return;
    if(e.data instanceof ArrayBuffer&&e.data.byteLength===1&&new Uint8Array(e.data)[0]===1){
      if(sock.ckaReady)return;
      sock.ckaReady=true;$('terminalState').textContent='CONNECTED';$('terminalState').dataset.connected='true';
      if(term){term.options.disableStdin=false;term.options.cursorBlink=true;fitTerminal();term.focus();}
      else{$('fallbackCommand').disabled=false;$('fallbackCommand').focus();}
      return;
    }
    if(typeof e.data!=='string')return;
    if(term)term.write(e.data);
    else{const out=$('fallbackOutput');out.textContent+=e.data;out.scrollTop=out.scrollHeight;}
  };
  sock.onclose=()=>{
    if(state.socket!==sock)return;
    state.socket=null;sock.ckaReady=false;$('terminalState').textContent='DISCONNECTED';$('terminalState').dataset.connected='false';$('fallbackCommand').disabled=true;
    if(term){term.options.disableStdin=true;term.options.cursorBlink=false;term.writeln('\r\n\x1b[33m[Disconnected. Use Reconnect to open a terminal.]\x1b[0m');}
    else $('fallbackOutput').textContent+='\n[Disconnected]\n';
  };
  sock.onerror=()=>{
    if(state.socket===sock&&term)term.writeln('\r\n\x1b[31mTerminal connection error. Try Reconnect.\x1b[0m');
  };
}
function typeCommand(cmd){
  const data=cmd.replaceAll('\\n','\n'),sock=state.socket;
  if(sock?.readyState!==1||!sock.ckaReady){toast('Wait for the terminal to finish starting, or reconnect it.',true);return;}
  sock.send(JSON.stringify({type:'input',data}));state.term?.focus();
}
function registerEvents(){renderDayNav();$('taskList').addEventListener('click',onHelpClick);document.querySelectorAll('[data-left-tab]').forEach(el=>el.addEventListener('click',()=>showTab(el.dataset.leftTab)));document.querySelectorAll('[data-resource]').forEach(el=>el.addEventListener('click',()=>{state.resourceTab=el.dataset.resource;document.querySelectorAll('[data-resource]').forEach(b=>b.classList.toggle('active',b===el));renderResourceTable()}));$('setupBtn').onclick=()=>{if(!state.status){toast('Waiting for console status.',true);return}if(!state.status.clusterExists)runAction('create-cluster',state.day,true);else showConfirm(`Start ${unitLabel()}?`,`This starts ${exerciseCount()} exercises in cka-d${String(state.day).padStart(2,'0')}${isChapter()?'':' and its workshop namespace'}. Any other active day is ended first. Restarting discards this day's resources and answer files.`,()=>runAction('setup'))};$('cleanupBtn').onclick=()=>showConfirm(`End ${unitLabel()}?`,`Delete this lab's namespaces, clear its answer files and discard its session results. Passed exercises stay recorded. Other days are unaffected.`,()=>runAction('cleanup'));$('doctorBtn').onclick=()=>runAction('doctor');$('verifyBtn').onclick=()=>runAction('verify');$('resetBtn').onclick=()=>showConfirm(`Reset ${unitLabel()}?`,`This discards this day's resources and answer files, then prepares all ${exerciseCount()} exercises again.`,()=>runAction('setup'));$('refreshResources').onclick=refreshResources;$('refreshEvents').onclick=refreshResources;$('restartTerminal').onclick=connectTerminal;$('clearTerminal').onclick=()=>{if(state.term)state.term.clear();else $('fallbackOutput').textContent=''};$('closeJob').onclick=()=>{$('jobModal').classList.add('hidden')};$('jobDone').onclick=()=>{$('jobModal').classList.add('hidden')};$('fallbackCommand').addEventListener('keydown',e=>{if(e.key==='Enter'){typeCommand(e.target.value+'\n');e.target.value=''}});document.querySelectorAll('[data-cmd]').forEach(el=>el.addEventListener('click',()=>typeCommand(el.dataset.cmd.replace(/^kubectl /,`kubectl -n ${ns()} `))));$('menuButton').onclick=()=>toggleLibrary(!$('sidebar').classList.contains('open'));$('navOverview').onclick=()=>selectDay(1);window.addEventListener('resize',fitTerminal);}
function registerWorkspaceEvents(){
  $('closeLibrary').onclick=$('drawerBackdrop').onclick=()=>toggleLibrary(false);
  $('questionNav').onclick=e=>{const button=e.target.closest('[data-question]');if(button)chooseQuestion(Number(button.dataset.question));};
  $('previousQuestion').onclick=()=>chooseQuestion((workspace.questions[state.day]||0)-1);
  $('nextQuestion').onclick=()=>{chooseQuestion((workspace.questions[state.day]||0)+1);if(isChapter())showTab('knowledge')};
  $('flagQuestion').onclick=()=>{const task=tasksFromMarkdown(state.markdown)[workspace.questions[state.day]||0];if(!task)return;const key=`${state.day}:${task.id}`;workspace.flags[key]=!workspace.flags[key];renderTasks();};
  $('increaseFont').onclick=()=>changeFont(1);$('decreaseFont').onclick=()=>changeFont(-1);
  $('focusTerminal').onclick=()=>focusTerminal(!document.body.classList.contains('terminal-focus'));
  document.querySelector('.menu-items').addEventListener('click',()=>{document.querySelector('.lab-menu').open=false;});
  const divider=$('panelDivider');
  divider.onpointerdown=e=>{if(e.button!==0)return;divider.setPointerCapture(e.pointerId);document.body.classList.add('resizing');};
  divider.onpointermove=e=>{if(!divider.hasPointerCapture(e.pointerId))return;const rect=$('workspace').getBoundingClientRect();if(vscodeLayout()){resizePanel(rect.bottom-e.clientY);return;}resizePanels((e.clientX-rect.left)/rect.width*100);};
  divider.onpointerup=e=>{if(divider.hasPointerCapture(e.pointerId))divider.releasePointerCapture(e.pointerId);document.body.classList.remove('resizing');};
  divider.onlostpointercapture=()=>document.body.classList.remove('resizing');
  divider.onkeydown=e=>{if(vscodeLayout()){if(['ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();resizePanel(document.querySelector('.right-panel').clientHeight+(e.key==='ArrowUp'?20:-20));}return;}if(['ArrowLeft','ArrowRight','Home'].includes(e.key)){e.preventDefault();resizePanels(e.key==='Home'?38:workspace.width+(e.key==='ArrowLeft'?-2:2));}};
}
async function main(){
  // Clear progress saved by older versions; lab sessions are disposable.
  try{localStorage.removeItem('cka-checks');localStorage.removeItem('cka-workspace');sessionStorage.removeItem('cka-job');}catch{}
  try{course=await request('/api/curriculum');}catch(error){toast(`Could not load the curriculum: ${error.message}. Reload to retry.`,true);return;}
  $('curriculumSummary').textContent=`${course.days.length} labs / ${course.totalExercises} exercises`;
  await refreshProgress();workspace.day=course.days.find(d=>d.kind==='chapter')?.day||workspace.day;
  resizePanels(workspace.width);$('startExercise').onclick=()=>showTab('tasks');registerEvents();registerWorkspaceEvents();await refreshStatus();await selectDay(workspace.day);
  new ResizeObserver(fitTerminal).observe($('terminal'));
  setInterval(()=>{if(document.visibilityState==='visible'){refreshStatus();refreshResources()}},5000);
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!e.target.closest('.xterm')){toggleLibrary(false);focusTerminal(false);document.querySelector('.lab-menu').open=false;$('confirmModal').classList.add('hidden');$('jobModal').classList.add('hidden');}});
}
document.addEventListener('DOMContentLoaded',main);
