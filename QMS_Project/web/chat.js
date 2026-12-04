/* Skyline ERP v1.8.0 - internal messaging (staff <-> staff, team channels, company channel)
   Uses globals from department_workspace.html: $, esc, api, ME, PAGE, title, go, whenTxt
   Server: /api/chat/people | threads | msgs | send | read  (staff logins only; customers keep their own portal tickets) */
(function(){
var CH={threads:[],people:[],cur:null,msgs:[],last:0,timer:null,showNew:false,q:'',mobileConv:false,sending:false};
window.CHAT_UNREAD=0;
var css=document.createElement('style');
css.textContent='\
.chat{display:grid;grid-template-columns:320px 1fr;gap:0;height:calc(100vh - 150px);min-height:480px;background:var(--panel);border:1px solid var(--line);border-radius:22px;overflow:hidden;box-shadow:var(--shadow)}\
.chl{display:flex;flex-direction:column;border-right:1px solid var(--line);min-height:0;background:linear-gradient(180deg,#fbfcfe,#f5f8fc)}\
.chlh{padding:16px 16px 10px;display:flex;align-items:center;justify-content:space-between;gap:10px}.chlh b{font-size:17px}\
.chlist{overflow:auto;padding:4px 10px 14px;flex:1}\
.chsec{font-size:10.5px;letter-spacing:1.4px;text-transform:uppercase;color:var(--muted);padding:12px 8px 5px;font-weight:700}\
.cht{display:flex;gap:11px;align-items:center;width:100%;text-align:left;background:transparent;border:0;border-radius:14px;padding:10px;color:var(--ink);cursor:pointer;font:inherit}\
.cht:hover{background:#eaf0fa}.cht.on{background:#dfe9ff}\
.chav{flex:none;width:40px;height:40px;border-radius:14px;display:grid;place-items:center;color:#fff;font-weight:800;font-size:14px}\
.chtm{min-width:0;flex:1}.chtm b{display:block;font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.chtm small{display:block;color:var(--muted);font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\
.chun{background:#e5484d;color:#fff;border-radius:99px;font-size:11px;font-weight:800;padding:1px 7px;flex:none}\
.chr{display:flex;flex-direction:column;min-width:0;min-height:0}\
.chrh{display:flex;align-items:center;gap:12px;padding:14px 18px;border-bottom:1px solid var(--line);background:#fff}\
.chrh b{font-size:16px}.chrh small{color:var(--muted);display:block}\
.chmsgs{flex:1;overflow:auto;padding:18px;display:flex;flex-direction:column;gap:6px;background:radial-gradient(1200px 400px at 100% 0,#e9f0ff 0,transparent 60%),#f7f9fd}\
.chday{align-self:center;font-size:11px;color:var(--muted);background:#e8eef8;padding:3px 11px;border-radius:99px;margin:8px 0}\
.chm{max-width:min(560px,82%);padding:9px 13px;border-radius:18px;line-height:1.45;font-size:14px;word-break:break-word;box-shadow:0 1px 2px #1723370f}\
.chm.me{align-self:flex-end;background:linear-gradient(135deg,#2463eb,#4f86f7);color:#fff;border-bottom-right-radius:6px}\
.chm.th{align-self:flex-start;background:#fff;border:1px solid var(--line);border-bottom-left-radius:6px}\
.chm .who{font-size:11.5px;font-weight:700;margin-bottom:2px;color:#2463eb}.chm .tm{font-size:10.5px;opacity:.65;margin-top:3px;text-align:right}\
.chcomp{display:flex;gap:10px;align-items:flex-end;padding:12px 14px;border-top:1px solid var(--line);background:#fff}\
.chcomp textarea{flex:1;resize:none;max-height:120px;min-height:44px;border-radius:16px;padding:11px 14px;border:1px solid var(--line);font:inherit;background:#f5f8fc}\
.chcomp button{height:44px;border-radius:14px;padding:0 20px}\
.chempty{margin:auto;text-align:center;color:var(--muted);max-width:320px;padding:20px}.chempty .ic{font-size:42px}\
.chnew{padding:0 10px 8px}.chnew input{width:100%;border-radius:12px;padding:10px 12px;border:1px solid var(--line)}\
.chback{display:none;background:#eef3fb;color:var(--ink);border-radius:12px;padding:8px 12px}\
@media(max-width:820px){.chat{grid-template-columns:1fr;height:78vh;min-height:430px}.chat.conv .chl{display:none}.chat:not(.conv) .chr{display:none}.chback{display:inline-block}}';
document.head.appendChild(css);

var COL=['#2463eb','#0d9b70','#d28b13','#d74b55','#7c5cff','#0ea5b7','#e0662b','#4f7a28'];
function colOf(s){var h=0;s=String(s||'');for(var i=0;i<s.length;i++)h=(h*31+s.charCodeAt(i))>>>0;return COL[h%COL.length]}
function ini(n){n=String(n||'?').trim().split(/\s+/);return ((n[0]||'?')[0]+(n[1]?n[1][0]:'')).toUpperCase()}
function parse(t){return new Date(String(t).replace(' ','T')+(String(t).indexOf('Z')>-1?'':'Z'))}
function hm(t){try{return parse(t).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'})}catch(e){return ''}}
function dayLbl(t){var d=parse(t),n=new Date(),y=new Date(Date.now()-864e5);if(d.toDateString()===n.toDateString())return 'Today';if(d.toDateString()===y.toDateString())return 'Yesterday';return d.toLocaleDateString(undefined,{day:'numeric',month:'short',year:'numeric'})}
function dmKey(a,b){var x=[String(a).toLowerCase(),String(b).toLowerCase()].sort();return 'dm:'+x[0]+'|'+x[1]}
function thMeta(th){return CH.threads.filter(function(t){return t.th===th})[0]}
function setBadge(n){window.CHAT_UNREAD=n;var b=document.querySelector('.navbtn .nbadge[data-chat]');var nb=Array.prototype.filter.call(document.querySelectorAll('.navbtn'),function(x){return /Messages/.test(x.textContent)})[0];
  if(!nb)return;if(b)b.remove();if(n>0){var s=document.createElement('span');s.className='nbadge';s.setAttribute('data-chat','1');s.textContent=n>99?'99+':n;nb.appendChild(s)}}
async function loadThreads(){try{var r=await api('/api/chat/threads');CH.threads=r.threads||[];setBadge(r.unread||0);return true}catch(e){return false}}

function listHTML(){
  var q=CH.q.toLowerCase(),T=CH.threads,out='';
  function row(t){var on=CH.cur===t.th,last=t.last,pre=last?(last.from_name?esc(String(last.from_name).split(' ')[0])+': ':'')+esc(String(last.body).slice(0,60)):'No messages yet';
    var ic=t.kind==='all'?'🏢':t.kind==='dept'?'👥':ini(t.label);var bg=t.kind==='all'?'#0d1b3a':t.kind==='dept'?'#0d9b70':colOf(t.with||t.label);
    return '<button class="cht'+(on?' on':'')+'" onclick="chatOpen(\''+esc(t.th)+'\')"><span class=chav style="background:'+bg+'">'+ic+'</span><span class=chtm><b>'+esc(t.label)+(t.sub?' <span style="font-weight:500;color:var(--muted)">· '+esc(t.sub)+'</span>':'')+'</b><small>'+pre+'</small></span>'+(t.unread?'<span class=chun>'+t.unread+'</span>':'')+'</button>'}
  var all=T.filter(function(t){return t.kind==='all'}),dp=T.filter(function(t){return t.kind==='dept'}),dm=T.filter(function(t){return t.kind==='dm'});
  dm.sort(function(a,b){return (b.last?b.last.id:0)-(a.last?a.last.id:0)});
  if(CH.showNew){
    var P=CH.people.filter(function(p){return !q||(p.name+' '+p.dept+' '+p.uid).toLowerCase().indexOf(q)>-1});
    out+='<div class=chnew><input id=chq placeholder="Search name or department…" value="'+esc(CH.q)+'" oninput="chatSearch(this.value)" autocomplete=off></div>';
    var by={};P.forEach(function(p){(by[p.dept]=by[p.dept]||[]).push(p)});
    Object.keys(by).forEach(function(d){out+='<div class=chsec>'+esc(d)+'</div>'+by[d].map(function(p){return '<button class=cht onclick="chatOpen(\''+esc(dmKey(ME.uid,p.uid))+'\')"><span class=chav style="background:'+colOf(p.uid)+'">'+esc(ini(p.name))+'</span><span class=chtm><b>'+esc(p.name)+'</b><small>'+esc(p.role==='owner'?'Owner':p.role==='dept_owner'?'Department Owner':p.role==='hr'?'HR':'Employee')+'</small></span></button>'}).join('')});
    return out||'<div class=chempty>No one found</div>'}
  if(all.length)out+='<div class=chsec>Company</div>'+all.map(row).join('');
  if(dp.length)out+='<div class=chsec>'+(ME.role==='owner'?'Department teams':'My team')+'</div>'+dp.map(row).join('');
  out+='<div class=chsec>Direct messages</div>'+(dm.length?dm.map(row).join(''):'<div class=chempty style="padding:10px"><small>Press “＋ New” to message anyone in any department.</small></div>');
  return out}

function convHTML(){
  if(!CH.cur)return '<div class=chempty><div class=ic>💬</div><h3>Messages</h3><p>Pick a conversation, or press “＋ New” to message anyone in any department.</p></div>';
  var m=thMeta(CH.cur),lab=m?m.label:(function(){var p=CH.people.filter(function(x){return dmKey(ME.uid,x.uid)===CH.cur})[0];return p?p.name:'New message'})();
  var sub=!m||m.kind==='dm'?(m&&m.sub?m.sub:(function(){var p=CH.people.filter(function(x){return dmKey(ME.uid,x.uid)===CH.cur})[0];return p?p.dept:''})()):(m.kind==='all'?'Everyone in Skyline':'Everyone in this department · Owner can see it');
  var bg=!m||m.kind==='dm'?colOf((m&&m.with)||lab):(m.kind==='all'?'#0d1b3a':'#0d9b70'),ic=!m||m.kind==='dm'?ini(lab):(m.kind==='all'?'🏢':'👥');
  return '<div class=chrh><button class=chback onclick="chatBack()">‹ Back</button><span class=chav style="background:'+bg+'">'+ic+'</span><div><b>'+esc(lab)+'</b><small>'+esc(sub)+'</small></div></div><div class=chmsgs id=chmsgs></div><div class=chcomp><textarea id=chtxt rows=1 maxlength=1000 placeholder="Write a message…" onkeydown="chatKey(event)"></textarea><button onclick="chatSend()">Send ➤</button></div>'}

function msgsHTML(){
  if(!CH.msgs.length)return '<div class=chempty><div class=ic>👋</div><p>No messages yet. Say hello.</p></div>';
  var h='',d='';CH.msgs.forEach(function(m){var dl=dayLbl(m.created_at);if(dl!==d){d=dl;h+='<div class=chday>'+esc(dl)+'</div>'}
    var me=m.from_uid===ME.uid,grp=CH.cur&&CH.cur.indexOf('dm:')!==0;
    h+='<div class="chm '+(me?'me':'th')+'">'+(!me&&grp?'<div class=who>'+esc(m.from_name)+(m.from_dept?' · '+esc(m.from_dept):'')+'</div>':'')+esc(m.body).replace(/\n/g,'<br>')+'<div class=tm>'+hm(m.created_at)+'</div></div>'});return h}

function drawAll(keepText){
  var root=$('#app');if(!root)return;var txt=keepText&&$('#chtxt')?$('#chtxt').value:'';
  root.innerHTML='<div class="chat'+(CH.mobileConv?' conv':'')+'"><div class=chl><div class=chlh><b>Messages</b><button class=small onclick="chatToggleNew()">'+(CH.showNew?'✕ Close':'＋ New')+'</button></div><div class=chlist id=chlist>'+listHTML()+'</div></div><div class=chr id=chr>'+convHTML()+'</div></div>';
  if(CH.cur){var b=$('#chmsgs');if(b){b.innerHTML=msgsHTML();b.scrollTop=b.scrollHeight}if(txt&&$('#chtxt'))$('#chtxt').value=txt}}
function drawList(){var l=$('#chlist');if(l&&!(CH.showNew&&document.activeElement&&document.activeElement.id==='chq'))l.innerHTML=listHTML()}

window.chatPage=async function(){
  title('Messages','Talk to anyone in the company · department teams · company channel');
  $('#app').innerHTML='<div class=empty>Loading messages…</div>';
  await Promise.all([loadThreads(),api('/api/chat/people').then(function(r){CH.people=r}).catch(function(){})]);
  if(window.CHAT_GOTO){var g=window.CHAT_GOTO;window.CHAT_GOTO=null;var u=CH.threads.filter(function(t){return t.unread>0})[0];if(u)g=u.th;CH.cur=g;CH.mobileConv=true}
  else if(!CH.cur&&CH.threads.length&&window.innerWidth>820){CH.cur=(CH.threads.filter(function(t){return t.unread>0})[0]||CH.threads[0]).th}
  CH.showNew=false;CH.q='';
  if(CH.cur){await fetchMsgs(true);await loadThreads()}else CH.msgs=[];
  drawAll();startPoll()};
async function fetchMsgs(full){
  if(!CH.cur)return;var cur=CH.cur;
  try{var r=await api('/api/chat/msgs?th='+encodeURIComponent(cur)+'&open=1&after='+(full?0:CH.last));if(cur!==CH.cur)return;
    if(full){CH.msgs=r.msgs||[]}else if((r.msgs||[]).length){CH.msgs=CH.msgs.concat(r.msgs)}else return false;
    CH.last=CH.msgs.length?CH.msgs[CH.msgs.length-1].id:0;return true}catch(e){if(full){CH.msgs=[];CH.last=0}return false}}
function startPoll(){clearTimeout(CH.timer);CH.timer=setTimeout(tick,document.hidden?30000:4000)}
async function tick(){
  if(PAGE!=='chat'||!$('#chlist'))return;
  var before=JSON.stringify(CH.threads.map(function(t){return [t.th,t.unread,t.last&&t.last.id]}));
  await loadThreads();var got=await fetchMsgs(false);
  var after=JSON.stringify(CH.threads.map(function(t){return [t.th,t.unread,t.last&&t.last.id]}));
  if(got){var b=$('#chmsgs');if(b){var atEnd=b.scrollHeight-b.scrollTop-b.clientHeight<80;b.innerHTML=msgsHTML();if(atEnd)b.scrollTop=b.scrollHeight}}
  if(before!==after)drawList();startPoll()}

window.chatOpen=async function(th){CH.cur=th;CH.showNew=false;CH.q='';CH.mobileConv=true;CH.last=0;CH.msgs=[];drawAll();await fetchMsgs(true);
  var m=thMeta(th);if(m)m.unread=0;await loadThreads();drawAll();var t=$('#chtxt');if(t&&window.innerWidth>820)t.focus()};
window.chatBack=function(){CH.mobileConv=false;drawAll()};
window.chatToggleNew=function(){CH.showNew=!CH.showNew;CH.q='';drawList();var h=document.querySelector('.chlh button');if(h)h.textContent=CH.showNew?'✕ Close':'＋ New';if(CH.showNew){var q=$('#chq');if(q)q.focus()}};
window.chatSearch=function(v){CH.q=v;var l=$('#chlist');if(l){l.innerHTML=listHTML();var q=$('#chq');if(q){q.focus();q.setSelectionRange(v.length,v.length)}}};
window.chatKey=function(e){if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();chatSend()}};
window.chatSend=async function(){
  var t=$('#chtxt');if(!t||CH.sending||!CH.cur)return;var body=t.value.trim();if(!body)return;CH.sending=true;
  try{await api('/api/chat/send',{th:CH.cur,body:body});t.value='';await fetchMsgs(CH.msgs.length===0);await loadThreads();
    var b=$('#chmsgs');if(b){b.innerHTML=msgsHTML();b.scrollTop=b.scrollHeight}drawList()}
  catch(e){if(typeof toast==='function')toast('⚠ '+e.message)}
  CH.sending=false;if(t)t.focus()};

/* open from a notification banner */
window.chatFromNotif=function(){window.CHAT_GOTO='x';go('chat')};
/* unread badge on every page, even when the Messages page is not open */
function bg(){if(typeof ME==='undefined'||!ME||ME.role==='tv'||ME.role==='customer')return;if(PAGE!=='chat')loadThreads()}
setInterval(function(){if(!document.hidden)bg()},20000);setTimeout(bg,2500);
})();
