/* Skyline ERP v1.7.0 - iPhone-style notifications (shared by staff workspace and customer portal)
   - Banner: frosted-glass card slides down from the top, swipe up / tap to dismiss, stacks up to 3.
   - Notification Centre: grouped list (Today / Earlier) in rounded glass cards, "Clear" and per-item dismiss.
   - toast() is replaced so every small message uses the same banner look.
   Public:  IOSN.banner({title,body,kind,onclick,sound}) , IOSN.centre(el,items,opts) , IOSN.install({appName,icon}) */
(function(){
if(window.IOSN)return;
var KIND={approval:['✓','#34c759','#30b0c7'],meeting:['◷','#ff3b30','#ff9500'],meeting_request:['◷','#ff3b30','#ff9500'],md:['★','#af52de','#5e5ce6'],
 order:['▣','#0a84ff','#5ac8fa'],doc:['✎','#ff9f0a','#ff6b3d'],invoice:['₹','#30b0c7','#34c759'],support:['✉','#5e5ce6','#0a84ff'],
 ok:['✓','#34c759','#30d158'],err:['!','#ff453a','#ff9f0a'],info:['●','#0a84ff','#5ac8fa']};
function kindOf(k){k=String(k||'info');if(KIND[k])return KIND[k];if(k.indexOf('meeting')===0)return KIND.meeting;if(k.indexOf('md_')===0)return KIND.md;if(k.indexOf('approv')===0)return KIND.approval;return KIND.info}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]})}
var css=document.createElement('style');css.textContent='\
#iosStack{position:fixed;left:50%;top:max(10px,env(safe-area-inset-top));transform:translateX(-50%);width:min(392px,calc(100vw - 16px));z-index:2147483000;pointer-events:none;perspective:900px}\
.ib{position:absolute;left:0;right:0;top:0;pointer-events:auto;touch-action:pan-x;display:flex;gap:11px;align-items:flex-start;padding:12px 14px 12px 12px;border-radius:24px;color:#111;\
 background:rgba(246,246,248,.74);-webkit-backdrop-filter:saturate(180%) blur(28px);backdrop-filter:saturate(180%) blur(28px);\
 box-shadow:0 18px 50px rgba(0,0,0,.22),0 2px 6px rgba(0,0,0,.08),inset 0 0 0 .5px rgba(255,255,255,.7);\
 transform:translateY(-130%) scale(.96);opacity:0;transition:transform .5s cubic-bezier(.2,1.1,.3,1),opacity .35s,top .35s;cursor:pointer;font:14px/1.3 -apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Inter,Roboto,Arial,sans-serif}\
.ib.in{transform:translateY(0) scale(1);opacity:1}.ib.out{transform:translateY(-140%) scale(.95);opacity:0;transition:transform .35s ease-in,opacity .3s}\
.ib.back1{transform:translateY(10px) scale(.95);opacity:.8}.ib.back2{transform:translateY(19px) scale(.9);opacity:.55}\
.ib.back1 .tx,.ib.back2 .tx,.ib.back1 .ico,.ib.back2 .ico{opacity:0}.ib.drag{transition:none}\
.ib .ico{width:38px;height:38px;border-radius:9px;flex:none;display:grid;place-items:center;color:#fff;font-weight:800;font-size:18px;overflow:hidden;box-shadow:inset 0 0 0 .5px rgba(0,0,0,.12)}\
.ib .ico img{width:100%;height:100%;object-fit:contain;background:#fff}\
.ib .tx{min-width:0;flex:1}.ib .ibt{display:flex;align-items:center;gap:6px;font-size:11.5px;letter-spacing:.2px;color:rgba(60,60,67,.75);text-transform:uppercase;font-weight:600}\
.ib .ibt i{margin-left:auto;font-style:normal;text-transform:none;font-weight:500}\
.ib b{display:block;font-size:15px;font-weight:650;margin-top:1px;overflow-wrap:anywhere;color:#000}\
.ib p{margin:1px 0 0;font-size:14.5px;line-height:1.3;color:rgba(0,0,0,.82);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}\
.ib .grab{position:absolute;left:50%;bottom:4px;width:36px;height:4px;border-radius:4px;background:rgba(60,60,67,.28);transform:translateX(-50%)}\
.ibcount{position:absolute;right:16px;top:-6px;display:none}\
@media(prefers-color-scheme:dark){.ib{background:rgba(44,44,48,.74);color:#fff;box-shadow:0 18px 50px rgba(0,0,0,.5),inset 0 0 0 .5px rgba(255,255,255,.14)}.ib b{color:#fff}.ib p{color:rgba(255,255,255,.85)}.ib .ibt{color:rgba(235,235,245,.62)}.ib .grab{background:rgba(235,235,245,.3)}}\
/* ---- notification centre ---- */\
.ncen{position:absolute;top:50px;right:0;width:min(400px,94vw);max-height:78vh;overflow:auto;z-index:2147482000;border-radius:28px;padding:6px 10px 12px;\
 background:linear-gradient(180deg,rgba(236,240,250,.86),rgba(222,229,244,.88));-webkit-backdrop-filter:saturate(180%) blur(30px);backdrop-filter:saturate(180%) blur(30px);\
 box-shadow:0 30px 80px rgba(10,20,50,.35),inset 0 0 0 .5px rgba(255,255,255,.8);animation:ncin .38s cubic-bezier(.2,1.1,.3,1);overscroll-behavior:contain;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Inter,Roboto,Arial,sans-serif;color:#111}\
@keyframes ncin{from{opacity:0;transform:translateY(-14px) scale(.96);transform-origin:top right}}\
.ncen.hide{display:none}\
.ncen h3{font-size:28px;letter-spacing:-.6px;margin:0;padding:14px 8px 2px;font-weight:800}\
.nchd{display:flex;align-items:flex-end;justify-content:space-between;padding-right:6px}\
.nchd button{background:rgba(120,120,128,.18);color:#111;border:0;border-radius:99px;padding:5px 12px;font-size:12.5px;font-weight:650;cursor:pointer}\
.ncgrp{font-size:13px;font-weight:700;color:rgba(60,60,67,.7);padding:14px 8px 6px;letter-spacing:.2px}\
.nc{position:relative;display:flex;gap:11px;align-items:flex-start;background:rgba(255,255,255,.78);border-radius:20px;padding:11px 12px;margin-bottom:8px;cursor:pointer;box-shadow:0 1px 0 rgba(0,0,0,.03);transition:transform .25s,opacity .25s;touch-action:pan-y}\
.nc:hover{background:rgba(255,255,255,.95)}.nc.gone{transform:translateX(-110%);opacity:0}\
.nc .ico{width:36px;height:36px;border-radius:9px;flex:none;display:grid;place-items:center;color:#fff;font-weight:800;font-size:16px}\
.nc .tx{min-width:0;flex:1}.nc b{display:block;font-size:14.5px;font-weight:650;overflow-wrap:anywhere}.nc p{margin:1px 0 0;font-size:13.5px;color:rgba(0,0,0,.72);overflow-wrap:anywhere}\
.nc .t{font-size:11.5px;color:rgba(60,60,67,.6);white-space:nowrap;margin-left:6px}.nc .row{display:flex;align-items:baseline;justify-content:space-between}\
.nc.unread:before{content:"";position:absolute;left:-1px;top:50%;width:7px;height:7px;margin-top:-3.5px;border-radius:50%;background:#0a84ff;box-shadow:0 0 0 3px rgba(10,132,255,.18)}\
.nc .x{position:absolute;right:8px;top:8px;width:22px;height:22px;border-radius:50%;border:0;background:rgba(120,120,128,.22);color:#333;font-size:12px;line-height:1;padding:0;display:none;cursor:pointer}\
.nc:hover .x{display:block}@media(hover:none){.nc .x{display:none!important}}\
.ncempty{padding:44px 16px;text-align:center;color:rgba(60,60,67,.7)}.ncempty b{display:block;font-size:44px;margin-bottom:6px}\
.ncfoot{padding:4px 4px 0}.ncfoot button{width:100%;border:0;border-radius:14px;padding:10px;background:rgba(10,132,255,.14);color:#0a63d1;font-weight:700;cursor:pointer}\
@media(max-width:600px){.ncen{position:fixed;left:8px;right:8px;top:max(8px,env(safe-area-inset-top));width:auto;max-height:88vh}}\
@media(prefers-color-scheme:dark){.ncen{background:linear-gradient(180deg,rgba(40,44,60,.88),rgba(24,27,40,.9));color:#fff}.ncen h3{color:#fff}.nchd button{color:#fff}.ncgrp{color:rgba(235,235,245,.6)}.nc{background:rgba(70,72,86,.62)}.nc:hover{background:rgba(88,90,106,.8)}.nc p{color:rgba(255,255,255,.78)}.nc .t{color:rgba(235,235,245,.5)}.ncempty{color:rgba(235,235,245,.6)}}\
';
document.head.appendChild(css);

var APP={appName:'Skyline ERP',icon:'/icon-192.png'},stack=null,live=[];
function root(){if(!stack){stack=document.createElement('div');stack.id='iosStack';stack.setAttribute('aria-live','polite');document.body.appendChild(stack)}return stack}
function layout(){live.forEach(function(b,i){var n=live.length-1-i;b.el.classList.remove('back1','back2');if(n===1)b.el.classList.add('back1');if(n>=2)b.el.classList.add('back2');b.el.style.zIndex=10+i;b.el.style.pointerEvents=n===0?'auto':'none';if(n>2)b.el.style.opacity=0})}
function dismiss(b,tapped){if(b.gone)return;b.gone=true;clearTimeout(b.t);b.el.classList.remove('in');b.el.classList.add('out');live=live.filter(function(x){return x!==b});layout();setTimeout(function(){b.el.remove()},420)}
function banner(o){
  o=o||{};if(!document.body){return}var k=kindOf(o.kind),el=document.createElement('div');el.className='ib';el.setAttribute('role','status');
  var icon=o.logo?'<span class="ico"><img src="'+esc(o.logo)+'" alt=""></span>':'<span class="ico" style="background:linear-gradient(145deg,'+k[1]+','+k[2]+')">'+(o.glyph||k[0])+'</span>';
  var body=o.body?'<p>'+esc(o.body)+'</p>':'';
  el.innerHTML=icon+'<div class="tx"><div class="ibt"><span>'+esc(o.app||APP.appName)+'</span><i>'+esc(o.when||'now')+'</i></div><b>'+esc(o.title||'')+'</b>'+body+'</div><span class="grab"></span>';
  root().appendChild(el);var b={el:el,t:0,gone:false};live.push(b);if(live.length>3){dismiss(live[0])}layout();
  requestAnimationFrame(function(){requestAnimationFrame(function(){el.classList.add('in')})});
  var ms=o.ms||5200;function arm(){clearTimeout(b.t);b.t=setTimeout(function(){dismiss(b)},ms)}arm();
  el.addEventListener('mouseenter',function(){clearTimeout(b.t)});el.addEventListener('mouseleave',arm);
  // swipe up / sideways to dismiss, tap to open
  var sx=0,sy=0,dx=0,dy=0,down=false,moved=false;
  el.addEventListener('pointerdown',function(e){down=true;moved=false;sx=e.clientX;sy=e.clientY;dx=dy=0;clearTimeout(b.t);el.classList.add('drag');try{el.setPointerCapture(e.pointerId)}catch(x){}});
  el.addEventListener('pointermove',function(e){if(!down)return;dx=e.clientX-sx;dy=Math.min(0,e.clientY-sy);if(Math.abs(dx)>6||Math.abs(dy)>6)moved=true;el.style.transform='translate('+dx+'px,'+dy+'px)';el.style.opacity=String(Math.max(.2,1-Math.abs(dx)/260-Math.abs(dy)/120))});
  function up(){if(!down)return;down=false;el.classList.remove('drag');if(Math.abs(dx)>90||dy<-34){el.style.transform='';el.style.opacity='';dismiss(b);return}el.style.transform='';el.style.opacity='';if(!moved){dismiss(b,true);if(o.onclick)try{o.onclick()}catch(x){}}else arm()}
  el.addEventListener('pointerup',up);el.addEventListener('pointercancel',up);
  return b}
function when(t){try{var d=new Date(String(t).replace(' ','T')+(/Z|[+-]\d\d:?\d\d$/.test(String(t))?'':'Z')),m=Math.round((Date.now()-d)/60000);if(isNaN(m))return '';if(m<1)return 'now';if(m<60)return m+'m ago';if(m<1440)return Math.round(m/60)+'h ago';if(m<2880)return 'Yesterday';return d.toLocaleDateString(undefined,{day:'numeric',month:'short'})}catch(e){return ''}}
function dayKey(t){try{var d=new Date(String(t).replace(' ','T')+(/Z|[+-]\d\d:?\d\d$/.test(String(t))?'':'Z'));return (Date.now()-d)<86400000&&new Date().getDate()===d.getDate()?'Today':'Earlier'}catch(e){return 'Earlier'}}
/* items: [{id,title,body,kind,at,unread}] ; opts:{onopen(item),onclear(),onread(item),onremove(item),footer:{label,fn}} */
function centre(el,items,opts){opts=opts||{};items=items||[];
  var groups={Today:[],Earlier:[]};items.forEach(function(n){groups[dayKey(n.at)].push(n)});
  var h='<div class="nchd"><h3>Notifications</h3>'+(items.length?'<button data-a="clear">Clear all</button>':'')+'</div>';
  if(!items.length)h+='<div class="ncempty"><b>🔔</b>You’re all caught up.<br><small>New updates will appear here.</small></div>';
  ['Today','Earlier'].forEach(function(g){if(!groups[g].length)return;h+='<div class="ncgrp">'+g+'</div>';groups[g].forEach(function(n){var k=kindOf(n.kind);
    h+='<div class="nc'+(n.unread?' unread':'')+'" data-id="'+esc(n.id)+'"><span class="ico" style="background:linear-gradient(145deg,'+k[1]+','+k[2]+')">'+(n.glyph||k[0])+'</span><div class="tx"><div class="row"><b>'+esc(n.title)+'</b><span class="t">'+when(n.at)+'</span></div>'+(n.body?'<p>'+esc(n.body)+'</p>':'')+'</div><button class="x" data-x="1" aria-label="Dismiss">✕</button></div>'});});
  if(opts.footer)h+='<div class="ncfoot"><button data-a="foot">'+esc(opts.footer.label)+'</button></div>';
  el.innerHTML=h;
  el.querySelectorAll('.nc').forEach(function(card){var id=card.getAttribute('data-id'),it=items.filter(function(x){return String(x.id)===id})[0];
    var sx=0,dx=0,dn=false;
    card.addEventListener('pointerdown',function(e){if(e.target.closest('.x'))return;dn=true;sx=e.clientX;dx=0});
    card.addEventListener('pointermove',function(e){if(!dn)return;dx=Math.min(0,e.clientX-sx);if(dx<-6)card.style.transform='translateX('+dx+'px)'});
    function end(){if(!dn)return;dn=false;if(dx<-90){card.classList.add('gone');setTimeout(function(){if(opts.onremove)opts.onremove(it)},220)}else{card.style.transform=''}}
    card.addEventListener('pointerup',end);card.addEventListener('pointercancel',end);
    card.addEventListener('click',function(e){if(e.target.closest('.x')){e.stopPropagation();card.classList.add('gone');setTimeout(function(){if(opts.onremove)opts.onremove(it)},220);return}if(Math.abs(dx)>6)return;if(opts.onopen)opts.onopen(it)})});
  var c=el.querySelector('[data-a=clear]');if(c)c.addEventListener('click',function(e){e.stopPropagation();if(opts.onclear)opts.onclear()});
  var f=el.querySelector('[data-a=foot]');if(f)f.addEventListener('click',function(e){e.stopPropagation();opts.footer.fn()})}
/* the classic soft "tri-tone" style ding, only when the page already allowed audio */
var AC=null;function ding(){try{var A=window.AudioContext||window.webkitAudioContext;if(!A)return;AC=AC||new A();if(AC.state!=='running')return;var t=AC.currentTime;[[1318.5,0],[1568,.12],[2093,.24]].forEach(function(p){var o=AC.createOscillator(),g=AC.createGain();o.type='sine';o.frequency.value=p[0];g.gain.setValueAtTime(.0001,t+p[1]);g.gain.exponentialRampToValueAtTime(.12,t+p[1]+.01);g.gain.exponentialRampToValueAtTime(.0001,t+p[1]+.9);o.connect(g);g.connect(AC.destination);o.start(t+p[1]);o.stop(t+p[1]+1)});if(navigator.vibrate)navigator.vibrate([40,30,40])}catch(e){}}
function install(o){APP=Object.assign(APP,o||{});
  // replace the plain toast with the banner look; messages that look like errors get the red glyph
  window.toast=function(m){m=String(m==null?'':m);var bad=/fail|error|not |cannot|can't|invalid|denied|unavailable|too many|incorrect|required|choose|write|enter|first/i.test(m)&&!/^(saved|sent|created)/i.test(m);
    banner({title:m.length>60?APP.appName:m,body:m.length>60?m:'',kind:bad?'err':'ok',ms:3200,app:APP.appName})};
  var old=document.getElementById('toast');if(old)old.remove()}
window.IOSN={banner:banner,centre:centre,install:install,ding:ding,when:when,kindOf:kindOf};
})();
