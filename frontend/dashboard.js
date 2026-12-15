'use strict';
const $ = id => document.getElementById(id);
let token = '', principal = null, session = 0, busy = false;
// Keep the exact operation and key in memory after an ambiguous failure.
let pendingWrite = null;
function notice(message, error = false) { $('notice').textContent = message; $('notice').className = error ? 'error' : ''; }
function node(tag, text) { const el = document.createElement(tag); el.textContent = String(text ?? ''); return el; }
function disconnect() {
  session++; token = ''; principal = null; pendingWrite = null; busy = false;
  $('workspace').hidden = true; $('login').hidden = false; $('logout').hidden = true;
  $('identity').textContent = ''; $('token').value = ''; $('description').value = ''; $('question').value = '';
  for (const id of ['inventory','tickets','audit','evidence','project','asset']) $(id).replaceChildren();
}
async function api(path, method = 'GET', body, key) {
  const epoch = session;
  const headers = {'Authorization': 'Bearer ' + token};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (key) headers['Idempotency-Key'] = key;
  const response = await fetch(path, {method, headers, body: body === undefined ? undefined : JSON.stringify(body), cache:'no-store', credentials:'omit', redirect:'error'});
  if (epoch !== session) throw new Error('Session changed');
  if (response.status === 401) { disconnect(); throw new Error('Session expired or invalid. Reconnect with a valid token.'); }
  const data = await response.json();
  if (epoch !== session) throw new Error('Session changed');
  if (!response.ok) { const e = new Error(typeof data.detail === 'string' ? data.detail : 'Request rejected (' + response.status + ')'); e.status = response.status; throw e; }
  return data;
}
function table(id, items, render) { const target = $(id); target.replaceChildren(); for (const item of items) { const row = document.createElement('tr'); for (const value of render(item)) { const td = document.createElement('td'); td.append(value instanceof Node ? value : document.createTextNode(String(value ?? ''))); row.append(td); } target.append(row); } }
function options(id, items, label) { const target = $(id), selected = target.value; target.replaceChildren(new Option('Select…', '')); for (const item of items) target.append(new Option(label(item), item.id)); if (items.some(i=>i.id===selected)) target.value=selected; }
const money = n => Number(n).toLocaleString('en-IN');
function action(label, path, body, danger=false) { const b=node('button',label); b.type='button'; b.className=danger?'danger':'secondary'; b.addEventListener('click',()=>write(path,body,label)); return b; }
function actions(t) {
  const el = document.createElement('div');
  if (principal.role === 'manager' && principal.employee_id !== t.employee_id && t.status === 'pending') {
    const stages = [];
    if (t.same_department && !t.manager_approved) stages.push('manager');
    if (principal.department_id === 'D004' && t.manager_approved && t.finance_required && !t.finance_approved) stages.push('finance');
    for (const stage of stages) for (const decision of ['approved','rejected']) el.append(action(stage+' '+decision, '/transactions/requests/'+t.id+'/review', {stage,decision}, decision==='rejected'));
  }
  if (principal.role === 'admin' && t.status === 'approved') el.append(action('Allocate GPU','/transactions/requests/'+t.id+'/allocate'));
  if (!el.childNodes.length) el.textContent='—';
  return el;
}
async function refresh() {
  const epoch = session;
  const [inventory,projects,tickets,audit] = await Promise.all(['inventory','projects','tickets','audit'].map(x=>api('/dashboard/'+x)));
  if (epoch !== session) return;
  const available=inventory.filter(x=>x.status==='available');
  $('available').textContent=available.length; $('request-count').textContent=tickets.length;
  $('pending').textContent=tickets.filter(t=>t.status==='pending').length; $('completed').textContent=tickets.filter(t=>t.status==='completed').length;
  table('inventory',inventory,x=>[x.id,x.name,money(x.cost),x.status]);
  options('project',projects,x=>x.id+' · '+x.name); options('asset',available,x=>x.id+' · '+x.name+' · ₹'+money(x.cost));
  $('create-panel').hidden=!['employee','manager'].includes(principal.role);
  table('tickets',tickets,t=>[t.id,t.employee_id,t.asset_id,t.project_id,t.status,(t.manager_approved?'Manager ✓':'Manager —')+' / '+(t.finance_required?(t.finance_approved?'Finance ✓':'Finance —'):'Finance N/A'),actions(t)]);
  table('audit',audit,a=>[a.ticket_id,a.actor_id,a.action,new Date(a.created_at).toLocaleString()]);
}
async function write(path, body, label) {
  if (busy || !principal) return;
  const signature = JSON.stringify([path,body]);
  if (pendingWrite && pendingWrite.signature!==signature) { notice('An earlier operation may have succeeded. Retry the same action and values before submitting a different write, or disconnect and review the audit history.',true); return; }
  if (!confirm('Confirm '+label+'? This changes synthetic enterprise records.')) return;
  const epoch=session; busy=true;
  pendingWrite ||= {signature,key:crypto.randomUUID()};
  try { const result=await api(path,'POST',body,pendingWrite.key); pendingWrite=null; notice('Operation confirmed: ticket '+result.ticket_id+' · '+result.status); try {await refresh();} catch(e) { if(epoch===session) notice('Operation succeeded, but refresh failed: '+e.message,true); } }
  catch(e) { if(epoch===session) { if(e.status>=400 && e.status<500) pendingWrite=null; notice(e.message+(pendingWrite?' — retry the same action to reuse its idempotency key.':''),true); } }
  finally { if(epoch===session) busy=false; }
}
$('login').addEventListener('submit',async e=>{e.preventDefault(); if(busy) return; const entered=$('token').value.trim(); disconnect(); token=entered; const epoch=session; busy=true; try {principal=await api('/auth/me'); if(epoch!==session)return; $('identity').textContent=principal.name+' · '+principal.role+' · '+principal.department_id; $('login').hidden=true; $('logout').hidden=false; await refresh(); if(epoch!==session)return; $('workspace').hidden=false; notice('Connected.');} catch(e){if(epoch===session)disconnect();notice(e.message,true);} finally {if(epoch===session)busy=false;}});
$('logout').addEventListener('click',()=>{disconnect();notice('Disconnected.');});
$('refresh').addEventListener('click',async()=>{const epoch=session;try{await refresh();if(epoch===session)notice('Refreshed.');}catch(e){if(epoch===session)notice(e.message,true);}});
$('create').addEventListener('submit',e=>{e.preventDefault();write('/transactions/requests',{project_id:$('project').value,asset_id:$('asset').value,description:$('description').value},'create request');});
$('policy').addEventListener('submit',async e=>{e.preventDefault();const epoch=session; const target=$('evidence');target.replaceChildren(node('p','Retrieving policy evidence…'));try{const result=await api('/dashboard/policies','POST',{query:$('question').value});if(epoch!==session)return;target.replaceChildren(node('h3',result.status.replaceAll('_',' ')));for(const c of result.citations){const article=document.createElement('article');article.append(node('b',c.source+' · chunk '+c.chunk_number),node('p',c.quote));target.append(article);}if(!result.citations.length)target.append(node('p',result.answer));for(const t of result.trace)target.append(node('p',t.stage+': '+(t.error?'retrieval error':t.accepted+' accepted / '+t.retrieved+' retrieved')));}catch(e){if(epoch===session)target.replaceChildren(node('p',e.message));}});
