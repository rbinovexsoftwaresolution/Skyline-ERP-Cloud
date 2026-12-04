/* Skyline ERP v1.4 - realtime dashboard (Server-Sent Events with polling fallback) + onboarding checklist.
   Depends on globals from department_workspace.html: $, esc, api, token, ME, PAGE, go, toast, ding, softRefresh, pollNotifs */
var LIVE={data:null,state:'connecting',es:null,poll:null,errs:0,at:0,change:0,vals:{},rt:0,lastRefresh:0};
function lmoney(n){n=Number(n||0);return (n<0?'-':'')+'₹ '+Math.abs(n).toLocaleString('en-IN',{maximumFractionDigits:0})}
function lini(s){return (String(s||'?').trim().split(/\s+/).map(x=>x[0]).slice(0,2).join('')||'?').toUpperCase()}
function lroleName(r){return ({owner:'Owner',hr:'HR',dept_owner:'Dept Owner',emp:'Employee'})[r]||r}
function liveStart(){
  if(LIVE.es||LIVE.poll||!token)return;
  if(!window.EventSource){livePoll();return}
  try{
    const es=new EventSource('/api/live?tok='+encodeURIComponent(token));LIVE.es=es;
    es.onopen=()=>{LIVE.state='on';LIVE.errs=0;liveHead()};
    es.addEventListener('snap',e=>{try{LIVE.errs=0;LIVE.state='on';liveSnap(JSON.parse(e.data))}catch(x){}});
    es.addEventListener('bye',()=>{es.close();LIVE.es=null;LIVE.state='off';liveHead()});
    es.onerror=()=>{LIVE.state='retry';liveHead();if(++LIVE.errs>=4){es.close();LIVE.es=null;livePoll()}};
  }catch(e){livePoll()}
}
function livePoll(){
  if(LIVE.poll)return;LIVE.state='poll';
  const tick=async()=>{try{const d=await api('/api/live/snapshot');LIVE.state='poll';liveSnap(d)}catch(e){LIVE.state='off';liveHead()}};
  tick();LIVE.poll=setInterval(tick,6000);
}
function liveSnap(d){
  const prev=LIVE.data;LIVE.data=d;LIVE.at=Date.now();
  const sig=x=>x?JSON.stringify([x.totals,(x.recent||[])[0]&&x.recent[0].id,x.erp&&x.erp.erp_approvals]):'';
  const changed=sig(prev)!==sig(d);if(changed)LIVE.change=Date.now();
  if(prev&&(d.unread||0)>(prev.unread||0)&&typeof pollNotifs==='function')pollNotifs();
  livePaint();
  // keep the rest of the page (tables, lists) fresh too, but not more often than every 8 s
  if(prev&&changed&&PAGE==='home'&&Date.now()-LIVE.lastRefresh>8000&&typeof softRefresh==='function'){
    clearTimeout(LIVE.rt);LIVE.rt=setTimeout(()=>{LIVE.lastRefresh=Date.now();softRefresh()},900)}
}
function liveStateText(){return ({on:'Connected · updates instantly',retry:'Reconnecting…',poll:'Updating every few seconds',off:'Offline · will retry',connecting:'Connecting…'})[LIVE.state]||''}
function liveHead(){const h=$('#liveState');if(h)h.textContent=liveStateText();const dot=$('#liveDot');if(dot)dot.className='livedot '+(LIVE.state==='on'||LIVE.state==='poll'?'on':LIVE.state==='off'?'off':'')}
function liveAgo(){const e=$('#liveAgo');if(!e||!LIVE.change)return;const s=Math.round((Date.now()-LIVE.change)/1000);e.textContent=s<4?'just now':s<60?s+' s ago':s<3600?Math.round(s/60)+' min ago':new Date(LIVE.change).toLocaleTimeString()}
setInterval(liveAgo,1000);
function lk(k,label,val,sub,cls){return `<div class="lk ${cls||''}" data-k="${k}" data-v="${esc(val)}"><span>${label}</span><b>${esc(val)}</b>${sub?`<small>${sub}</small>`:''}</div>`}
function liveInner(){
  const d=LIVE.data;
  const head=`<div class=livehead><span id=liveDot class="livedot"></span><b>LIVE</b><span class=lsub><span id=liveState></span>${LIVE.change?' · last change <span id=liveAgo></span>':''}</span><span class=sp></span>${d&&d.wide?`<span class=livechip>👥 ${(d.online||[]).length} online now</span>`:d?`<span class=livechip>👥 ${d.online} online</span>`:''}</div>`;
  if(!d)return head+`<div class=livebody><div class=lskel></div></div>`;
  const t=d.totals||{},e=d.erp,me=d.me||{};let k='';
  if(me.role==='owner'&&e){
    const wait=(t.pending_approvals||0)+(e.erp_approvals||0)+(d.pending_logins||0);
    k=lk('wait','Approvals waiting',wait,`${t.pending_approvals||0} work · ${e.erp_approvals||0} purchase/payment · ${d.pending_logins||0} logins`,wait?'warn':'good')+
      lk('open','Open department actions',t.open||0,`${t.meetings||0} meetings scheduled`)+
      lk('rep','Reports today',t.today_reports||0,`${t.week_reports||0} this week · ${t.month_reports||0} this month`)+
      lk('rev','Revenue',lmoney(e.revenue))+lk('exp','Expenses',lmoney(e.expenses))+
      lk('pl',e.profit<0?'Loss':'Profit',lmoney(e.profit),'',e.profit<0?'bad':e.profit>0?'good':'')+
      lk('proj','Active projects',e.active_projects,`${e.delayed_projects} delayed · ${e.projects} total`,e.delayed_projects?'warn':'')+
      lk('alert','Alerts',e.alerts,'delays, shortages, QC, risks',e.alerts?'bad':'good')+
      lk('md','Your open tasks',(d.md||{}).open||0,`${(d.md||{}).overdue||0} overdue`,((d.md||{}).overdue)?'bad':'')+
      lk('usr','Team logins',d.users||0,'')
  }else if(d.wide){
    k=lk('wait','Approvals waiting',t.pending_approvals||0,'',t.pending_approvals?'warn':'good')+lk('open','Open actions',t.open||0)+lk('rep','Reports today',t.today_reports||0,`${t.week_reports||0} this week`)+lk('mt','Meeting requests',t.incoming_meetings||0)
  }else{
    const x=(d.tiles||[])[0]||{};
    k=lk('open','Open actions',x.open||0,'in your department')+lk('wait','Waiting approval',x.pending_approvals||0,'',x.pending_approvals?'warn':'good')+lk('rep','Reports today',x.today_reports||0,`${x.week_reports||0} this week`)+lk('mt','Meetings',x.meetings||0,`${x.incoming_meetings||0} requests for you`)
  }
  let depts='';
  if(d.wide&&me.role!=='owner'){const mx=Math.max(1,...(d.tiles||[]).map(x=>x.open));  /* v1.8.0: owner already has the Department health board above */
    depts=`<div class=ldepts>${(d.tiles||[]).map(x=>`<div class=ld data-k="d_${esc(x.department)}" data-v="${x.open}/${x.pending_approvals}/${x.today_reports}"><div class=n><span>${esc(x.department)}</span><em class="${x.today_reports?'':'no'}">${x.today_reports?'report ✓':'no report'}</em></div><div class=m><span><b>${x.open}</b> open</span><span class=ap><b>${x.pending_approvals}</b> to approve</span></div><div class=bar><i style="width:${Math.round(x.open/mx*100)}%"></i></div></div>`).join('')}</div>`}
  const ICON={daily_report:'📝',weekly_report:'📅',task:'✔',safety_inspection:'🦺',hazard:'⚠',quality_ncr:'🔍',production_log:'🏭',maintenance:'🔧',purchase_request:'🛒',dispatch:'🚚',leave_request:'🌴',expense_request:'💳',design_change:'📐',stock_request:'📦',sales_followup:'📞',training:'🎓',handover:'🤝',meeting_action:'👥',inspection:'🔍',pdi:'✅',customer_issue:'📣',rework:'♻',grn:'📥',vendor_eval:'⭐',payment_followup:'💰',drawing_approval:'📐',gate_pass:'🚚',quotation:'📄',order_review:'📋',recruitment:'🧑‍💼',site_visit:'📍',installation:'🏗',service_call:'🛠',amc:'🔧'};
  const rec=(d.recent||[]).map(x=>`<div class=lrow><i>${ICON[x.kind]||'•'}</i><div><b>${esc(x.title)}</b><small>${esc(x.dept)} · ${esc(String(x.kind).replaceAll('_',' '))} · ${esc(x.status)} · ${esc(x.created_by)}</small></div></div>`).join('')||'<div class=lempty>Nothing yet. New work saved by your team appears here instantly.</div>';
  const nice=a=>{a=String(a||'');return a.replace(/^login$/,'signed in').replace(/^login \(email code\)$/,'signed in (email code)')};
  const act=(d.activity||[]).filter(x=>!/failed|wrong/i.test(x.act)||true).slice(0,10).map(x=>`<div class=lrow><i>${/fail|wrong/i.test(x.act)?'🚫':/login/i.test(x.act)?'🔑':'⚙'}</i><div><b>${esc(x.uid)} · ${esc(nice(x.act))}</b><small>${esc(x.ts)}${x.m?' · '+esc(x.m):''}</small></div></div>`).join('');
  const on=d.wide?`<div class=lbox><h4>Online now</h4><div class=lon>${(d.online||[]).map(u=>`<span title="${esc(lroleName(u.role))}${u.dept&&u.dept!=='All'?' · '+esc(u.dept):''}"><em>${esc(lini(u.name))}</em>${esc(u.name)}</span>`).join('')||'<div class=lempty>Only you.</div>'}</div></div>`:'';
  const right=me.role==='owner'?`<div style="display:grid;gap:16px">${on}<div class=lbox><h4>System activity</h4><div class=lfeed>${act||'<div class=lempty>No activity yet.</div>'}</div></div></div>`:(on?on:'');
  return head+`<div class=livebody><div class=lkpis>${k}</div>${depts}<div class="${right?'lcols':''}"><div class=lbox><h4>Latest work${d.wide?' across departments':' in your department'}</h4><div class=lfeed>${rec}</div></div>${right}</div></div>`;
}
function livePaint(){
  const p=$('#livePanel');if(!p)return;
  p.innerHTML=liveInner();
  p.querySelectorAll('[data-k]').forEach(el=>{const k=el.dataset.k,v=el.dataset.v;if(LIVE.vals[k]!==undefined&&LIVE.vals[k]!==v)el.classList.add('flash');LIVE.vals[k]=v});
  liveHead();liveAgo();
}
function liveHTML(){setTimeout(()=>{liveStart();livePaint()},0);return `<section class="card livecard" id="livePanel">${liveInner()}</section>`}

/* ---------------- Getting-started checklist (owner) ---------------- */
function onbHTML(){if(!ME||ME.role!=='owner')return '';setTimeout(onbLoad,0);return '<div id=onbBox></div>'}
async function onbLoad(){
  const box=$('#onbBox');if(!box)return;let o;
  try{o=await api('/api/onboarding')}catch(e){return}
  if(o.percent>=100){box.innerHTML='';return}
  if(o.dismissed){box.innerHTML=`<div style="text-align:right;margin:-4px 0 10px"><button class="small ghost" onclick="onbSet('dismissed',false)">Show getting-started checklist (${o.done}/${o.total})</button></div>`;return}
  const act=s=>s.go==='security'?`<button class="small secondary" onclick="ownerSetup2FA()">Set up</button>`:s.k==='depts'?`<button class="small secondary" onclick="go('departments')">Open</button> <button class="small ghost" onclick="onbSet('depts',true)">Mark reviewed</button>`:s.go?`<button class="small secondary" onclick="go('${s.go}')">Open</button>`:'';
  box.innerHTML=`<section class=onb><div class=onbtop><div class=onbring style="--p:${o.percent}" data-t="${o.percent}%"></div><div><h3>Getting started</h3><p>${o.done} of ${o.total} steps done. Finish these to get the most from Skyline ERP.</p></div><span class=sp></span><button class=secondary onclick="location.href='/setup.html#tok='+encodeURIComponent(token)">▶ Guided set-up</button><button class="small ghost" onclick="onbSet('dismissed',true)">Hide</button></div><div class=onbsteps>${o.steps.map(s=>`<div class="ostep ${s.done?'done':''}"><i>✓</i><div><b>${esc(s.label)}</b><small>${esc(s.hint)}</small>${s.done?'':act(s)}</div></div>`).join('')}</div></section>`;
}
async function onbSet(k,v){try{await api('/api/onboarding',{k,v});onbLoad()}catch(e){toast(e.message)}}
