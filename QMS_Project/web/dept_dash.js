/* Skyline ERP v1.7.0 - department-wise dashboards (additive; loaded after v16.js)
   Every department gets its own colour, icon, KPI tiles, quick-action tiles, priority board, per-work-type scorecard,
   daily checklist, live ERP register panel and the standard ERP KPIs to watch - modelled on how SAP / Odoo / NetSuite /
   ERPNext build role-based home pages (KPI strip -> actions -> exceptions -> drill-down).
   Uses globals from department_workspace.html: $, esc, api, ME, DATA, WORK, deptName, render, deptHome, ownerHome, setStatus, openItem, go, toast */
(function(){
(function(){var st=document.createElement('style');st.textContent='.ddlive{position:absolute;right:16px;top:14px;display:inline-flex;align-items:center;gap:7px;font-size:11.5px;background:#ffffff26;border:1px solid #ffffff40;color:#fff;border-radius:99px;padding:4px 11px;backdrop-filter:blur(6px)}.ddlive .livedot{width:8px;height:8px;border-radius:50%;background:#ffb4b4;display:inline-block}.ddlive .livedot.on{background:#46e3a0;box-shadow:0 0 0 4px #46e3a033}#ddHero{position:relative}';document.head.appendChild(st)})();
/* ---------------- extra work options (need the server kind whitelist updated too - see server files) ---------------- */
var ADD={
 Safety:[['incident','Incident investigation']],
 HR:[['appraisal','Appraisal / performance review'],['attendance_exception','Attendance exception / late-coming']],
 Quality:[['calibration','Gauge / instrument calibration'],['audit','Internal audit / 5S audit']],
 Production:[['oee_log','OEE & downtime analysis'],['material_issue','Material issue to line']],
 Stores:[['stock_audit','Stock audit / FIFO check'],['scrap_disposal','Scrap / obsolete disposal']],
 Purchase:[['po_followup','PO ageing / delivery follow-up'],['rate_contract','Rate contract / price comparison']],
 Accounts:[['gst_task','GST / TDS / statutory task'],['budget_review','Budget vs actual review']],
 Design:[['bom_release','BOM / drawing release']],
 Dispatch:[['transport_booking','Transport / vehicle booking'],['pod_followup','POD / delivery confirmation']],
 Sales:[['lead','New lead / enquiry'],['tender','Tender / bid tracking']],
 Maintenance:[['pm_schedule','PM schedule / checklist'],['spare_request','Spare parts request']],
 Projects:[['snag_list','Snag / punch list']],
 Service:[['spare_request','Spare parts request']]
};
Object.keys(ADD).forEach(function(d){if(!WORK[d])WORK[d]=[];ADD[d].forEach(function(x){if(!WORK[d].some(function(y){return y[0]===x[0]}))WORK[d].push(x)})});
var T={
 incident:'Incident investigation:\nDate / time / location:\nPeople involved:\nWhat happened:\nInjury / damage:\nImmediate action:\nRoot cause (5-Why):\nCorrective and preventive action, owner, due date:',
 appraisal:'Appraisal / review:\nEmployee ID and role:\nPeriod:\nGoals achieved:\nStrengths:\nImprovement areas:\nTraining need:\nRating and manager comment:',
 attendance_exception:'Attendance exception:\nEmployee ID:\nDate:\nIssue (late / absent / missed punch):\nReason given:\nAction (regularise / warn / leave adjust):',
 calibration:'Calibration record:\nInstrument ID / description:\nRange / least count:\nCalibrated on / next due:\nStandard used / certificate no.:\nResult (In tolerance / Adjusted / Reject):\nChecked by:',
 audit:'Internal / 5S audit:\nArea / process:\nAuditor:\nSort / Set in order / Shine / Standardise / Sustain scores:\nFindings:\nCorrective action, owner, due date:',
 oee_log:'OEE & downtime analysis:\nMachine / line / shift:\nPlanned production time:\nDowntime (min) and reason code:\nPerformance (speed loss):\nQuality loss (rejects):\nAvailability % / Performance % / Quality % / OEE %:\nAction to improve:',
 material_issue:'Material issue to line:\nJob / work order:\nItem / quantity:\nIssued by / received by:\nShortage or substitution:\nBalance to issue:',
 stock_audit:'Stock audit:\nStore / rack / bin:\nItems checked:\nBook qty vs physical qty:\nVariance and reason:\nFIFO / expiry / damage check:\nAdjustment approved by:',
 scrap_disposal:'Scrap / obsolete disposal:\nItem / lot / weight:\nReason (scrap / obsolete / damaged):\nBook value:\nDisposal route / party / rate:\nApproved by:',
 po_followup:'PO follow-up:\nPO no. / supplier:\nItem and ordered qty:\nPromised date / days late:\nSupplier response:\nImpact on production:\nEscalation needed (Y/N):',
 rate_contract:'Rate contract / price comparison:\nItem / specification:\nSupplier A / B / C rates:\nLead time and payment terms:\nRecommended supplier and reason:\nValid till:',
 gst_task:'Statutory task:\nType (GST / TDS / PF / ESI / other):\nPeriod:\nDue date:\nPrepared by / checked by:\nStatus and challan / acknowledgement no.:',
 budget_review:'Budget vs actual review:\nDepartment / head of account:\nBudget:\nActual so far:\nVariance and reason:\nAction / revised forecast:',
 bom_release:'BOM / drawing release:\nProduct / drawing no. and revision:\nBOM checked by:\nMaterial / process notes:\nReleased to (Production / Purchase / Stores):\nEffective date:',
 transport_booking:'Transport booking:\nOrder / invoice no.:\nTransporter and vehicle no.:\nLoading date / time:\nDestination and contact:\nFreight and payment terms:',
 pod_followup:'POD follow-up:\nInvoice / LR no.:\nCustomer:\nDelivered on:\nPOD received (Y/N):\nShortage / damage noted:\nNext action:',
 lead:'New lead / enquiry:\nCustomer and contact:\nRequirement / quantity:\nSource (referral / website / tender / visit):\nBudget and timeline:\nNext follow-up date and owner:',
 tender:'Tender / bid tracking:\nTender no. / authority:\nScope:\nEMD / fee:\nLast date of submission:\nTechnical and commercial status:\nResult / L1 rate:',
 pm_schedule:'Preventive maintenance:\nMachine / asset ID:\nFrequency (daily / weekly / monthly):\n[ ] Lubrication\n[ ] Fasteners and belts\n[ ] Electrical / safety interlocks\n[ ] Cleaning and filters\nNext due date:\nDone by:',
 spare_request:'Spare parts request:\nMachine / equipment:\nPart name and number:\nQuantity and urgency:\nIn stock? (Y/N):\nRequested by / approved by:',
 snag_list:'Snag / punch list:\nSite / order:\nItem:\nLocation:\nResponsible person:\nTarget closure date:\nStatus and photo reference:'
};
if(typeof fillTemplate==='function'){var _ft=fillTemplate;fillTemplate=function(){_ft();var k=$('#ikind')&&$('#ikind').value;if(k&&T[k]&&$('#idetails'))$('#idetails').value=T[k]}}

/* ---------------- per-department design ---------------- */
var KI={safety_inspection:'🦺',hazard:'⚠️',training:'🎓',weekly_report:'📈',task:'✅',incident:'🚨',inspection:'🔍',leave_request:'🏖️',recruitment:'🧑‍💼',appraisal:'⭐',attendance_exception:'⏱️',
 daily_report:'📝',quality_ncr:'🧪',pdi:'📋',customer_issue:'📣',calibration:'📐',audit:'🧹',production_log:'🏭',handover:'🔁',rework:'♻️',oee_log:'⚙️',material_issue:'📦',
 stock_request:'🛒',grn:'📥',stock_audit:'🔢',scrap_disposal:'🗑️',purchase_request:'🧾',vendor_eval:'🤝',po_followup:'⏳',rate_contract:'💱',expense_request:'💳',payment_followup:'💰',
 gst_task:'🏛️',budget_review:'📊',design_change:'✏️',drawing_approval:'📐',bom_release:'📑',dispatch:'🚚',gate_pass:'🛂',transport_booking:'🚛',pod_followup:'📬',sales_followup:'📞',
 quotation:'💬',order_review:'📃',lead:'🎯',tender:'🏗️',maintenance:'🔧',pm_schedule:'🗓️',spare_request:'🔩',installation:'🏗️',site_visit:'📍',snag_list:'📌',service_call:'🛠️',amc:'🧰'};
var D={
 Safety:{ico:'🦺',c:'#e8590c',c2:'#f59f00',tag:'Zero harm · inspections · incidents · training',
  k:[['Inspections today',['safety_inspection'],'today','Daily checklist'],['Open hazards',['hazard'],'open','Near-miss & hazards'],['Incidents open',['incident'],'open','Under investigation'],['Training (30 d)',['training'],'30d','Sessions held'],['Corrective actions',['task'],'open','Follow-up open']],
  chk:['Walk-through done and PPE compliance checked','Fire extinguishers / exits / first-aid box verified','Electrical panels and machine guards checked','Near-miss reported or confirmed none','Toolbox talk held for shift','Corrective actions reviewed with owners'],
  bench:['TRIR / LTIFR','Near-miss reports per month','Safety training hours','Corrective action closure time'],
  erp:function(E){var r=E.risk||[];return [['Open risks (register)',r.filter(function(x){return x.Status==='Open'}).length,r.some(function(x){return x.Status==='Open'})?'warn':'good']]}},
 HR:{ico:'👥',c:'#7048e8',c2:'#da77f2',tag:'People · attendance · leave · hiring',
  k:[['Leave requests',['leave_request'],'open','Waiting decision'],['Attendance reviews today',['daily_report'],'today','Daily review'],['Hiring / interviews',['recruitment'],'open','Open positions'],['Appraisals',['appraisal'],'open','In progress'],['Attendance exceptions',['attendance_exception'],'open','To regularise']],
  chk:['Yesterday’s attendance reviewed and exceptions closed','Pending leave requests decided','Interviews / joinings of the day confirmed','Helpdesk queries answered','Training attendance recorded','Statutory dates (PF / ESI / payroll) checked'],
  bench:['Absenteeism %','Attrition %','Time-to-hire','Training hours / employee'],
  erp:function(E){return [['Employees on record',(E.emp||[]).length,''],['Leave records',(E.lve||[]).length,'']]}},
 Quality:{ico:'🧪',c:'#0b7285',c2:'#22b8cf',tag:'First-pass yield · NCR / CAPA · PDI · complaints',
  k:[['Open NCR / CAPA',['quality_ncr'],'open','Containment & root cause'],['Incoming inspections',['inspection'],'open','Awaiting result'],['PDI done (7 d)',['pdi'],'7d','Before dispatch'],['Customer complaints',['customer_issue'],'open','Open'],['Calibration due',['calibration'],'open','Instruments']],
  chk:['Incoming material inspected before store entry','In-process checks logged for each job','PDI completed for every dispatch today','Open NCRs reviewed with owners','Calibration due list checked','Customer complaint actions followed up'],
  bench:['First-pass yield','Scrap / rework rate','Supplier defect rate','CAPA closure time','Cost of poor quality'],
  erp:function(E){var q=E.qc||[],f=q.filter(function(x){return x.Result==='Fail'||x.Result==='Hold'}).length,p=q.filter(function(x){return x.Result==='Pass'}).length;return [['QC records',q.length,''],['Fail / Hold',f,f?'bad':'good'],['Pass rate',q.length?Math.round(p/q.length*100)+'%':'—',q.length&&p/q.length<.9?'warn':'good']]}},
 Production:{ico:'🏭',c:'#d9480f',c2:'#ff922b',tag:'Shift output · downtime · rework · schedule',
  k:[['Shift reports today',['production_log'],'today','At least one per shift'],['Open work orders',['task'],'open','Plan follow-up'],['Rework / rejection',['rework'],'open','Open'],['OEE logs (7 d)',['oee_log'],'7d','Availability × speed × quality'],['Handovers open',['handover'],'open','Shift to shift']],
  chk:['Shift plan vs actual reviewed','Material availability confirmed for the day’s jobs','Downtime and its reason recorded','Rejection / rework logged with job no.','Safety and housekeeping checked on the line','Shift handover completed'],
  bench:['Schedule attainment','OEE','First-pass yield','Downtime by cause','Labour productivity'],
  erp:function(E){var p=E.pm||[],t=new Date().toISOString().slice(0,10),act=p.filter(function(x){return['Completed','Closed'].indexOf(x.Status||'')<0}),del=p.filter(function(x){return x.Status==='Delayed'||(x.End&&x.End<t&&x.Status!=='Completed')});return [['Active projects',act.length,''],['Delayed projects',del.length,del.length?'bad':'good']]}},
 Stores:{ico:'📦',c:'#1971c2',c2:'#4dabf7',tag:'Receipts · stock accuracy · reorder · FIFO',
  k:[['GRN today',['grn'],'today','Material receipts'],['Reorder requests',['stock_request'],'open','Waiting purchase'],['Stock audits',['stock_audit'],'open','Open'],['Scrap disposal',['scrap_disposal'],'open','To clear'],['Cycle-count tasks',['task'],'open','Bin checks']],
  chk:['All receipts of the day booked as GRN','Issues to production matched with job / work order','Items below minimum raised for reorder','Cycle count of the day’s bins done','FIFO / damage / expiry check done','Store handover completed'],
  bench:['Inventory accuracy','Inventory turns','Days on hand','Stock-out risk','Excess & obsolete stock'],
  erp:function(E){var i=E.inv||[],s=i.filter(function(x){return x.Status&&x.Status!=='OK'}).length;return [['Inventory items',i.length,''],['Shortage / low stock',s,s?'bad':'good']]}},
 Purchase:{ico:'🧾',c:'#2b8a3e',c2:'#69db7c',tag:'Requisitions · PO follow-up · supplier OTIF',
  k:[['Requisitions open',['purchase_request'],'open','RFQ / approval'],['PO follow-ups',['po_followup'],'open','Late / pending'],['Vendor evaluations',['vendor_eval'],'30d','Last 30 days'],['Rate contracts',['rate_contract'],'open','Price work'],['Supplier follow-ups',['task'],'open','Open']],
  chk:['New requisitions converted to RFQ / PO','POs due today / overdue chased','Supplier delivery vs promise date updated','Price comparison recorded for new items','Pending approvals escalated','Supplier rating updated after delivery'],
  bench:['Supplier OTIF','PO ageing','Lead-time variability','Purchase price variance','Spend under contract'],
  erp:function(E){var p=E.pur||[],pa=p.filter(function(x){return x.Status==='Pending Approval'}).length,op=p.filter(function(x){return['Received','Closed','Completed','Cancelled'].indexOf(x.Status||'')<0}).length;return [['Open purchase orders',op,''],['POs waiting MD approval',pa,pa?'warn':'good']]}},
 Accounts:{ico:'💼',c:'#364fc7',c2:'#748ffc',tag:'Receivables · payables · statutory · budget',
  k:[['Payment follow-ups',['payment_followup'],'open','Customer dues'],['Expense requests',['expense_request'],'open','Awaiting action'],['Statutory tasks',['gst_task'],'open','GST / TDS / PF'],['Budget reviews',['budget_review'],'open','Variance'],['Invoice follow-ups',['task'],'open','Open']],
  chk:['Day’s invoices raised and posted','Receipts matched to customer invoices','Overdue customers called / mailed','Vendor payments due this week planned','Statutory due dates checked','Cash and bank position reviewed'],
  bench:['Days sales outstanding','Payables ageing','Budget variance','Cash conversion cycle','Collection effectiveness'],
  erp:function(E){var a=E.acc||[],ri=a.filter(function(x){return x.Type==='Income'}).reduce(function(s,x){return s+(+x.Amount||0)},0),ex=a.filter(function(x){return x.Type==='Expense'}).reduce(function(s,x){return s+(+x.Amount||0)},0),f=function(n){return '₹ '+Number(n).toLocaleString('en-IN',{maximumFractionDigits:0})};return [['Income',f(ri),'good'],['Expense',f(ex),''],['Net',f(ri-ex),ri-ex<0?'bad':'good']]}},
 Design:{ico:'📐',c:'#862e9c',c2:'#cc5de8',tag:'Drawings · ECO · BOM · customer approvals',
  k:[['ECO / drawing changes',['design_change'],'open','Open'],['Customer drawing approvals',['drawing_approval'],'open','Waiting customer'],['BOM releases',['bom_release'],'open','To release'],['Engineering queries',['task'],'open','From shop floor'],['Drawings released (7 d)',['daily_report'],'7d','Release reports']],
  chk:['New orders have drawings started','Drawings sent for customer approval followed up','Engineering queries from shop answered','ECO impact on BOM / stock checked','Released drawings uploaded to the customer portal','Revision register updated'],
  bench:['Drawing release lead-time','ECO cycle time','Right-first-time drawings','Approval turnaround'],
  erp:function(){return []}},
 Dispatch:{ico:'🚚',c:'#c2255c',c2:'#f783ac',tag:'Readiness · documents · transport · POD',
  k:[['Dispatch checklists today',['dispatch'],'today','Readiness'],['Gate pass / e-way bill',['gate_pass'],'open','Documents'],['Transport bookings',['transport_booking'],'open','Vehicles'],['POD pending',['pod_followup'],'open','Awaiting proof'],['Delivery follow-ups',['task'],'open','Open']],
  chk:['PDI passed for every item leaving today','Packing, labels and quantities verified','Invoice, challan and e-way bill ready','Vehicle and driver details recorded','Customer informed of dispatch / ETA','POD of earlier dispatches chased'],
  bench:['On-time-in-full (OTIF)','Promise-date adherence','Freight cost / order','POD turnaround'],
  erp:function(){return []}},
 Sales:{ico:'📈',c:'#a61e4d',c2:'#ff6b6b',tag:'Enquiry → quotation → order · tenders · follow-up',
  k:[['Enquiries / quotations',['quotation'],'open','Open'],['Leads',['lead'],'open','To qualify'],['Tenders',['tender'],'open','Tracking'],['PO / order reviews',['order_review'],'open','Pending'],['Customer follow-ups',['sales_followup'],'open','Due']],
  chk:['New enquiries replied within a day','Quotations followed up (3-day rule)','Order PO reviewed against quotation','Customer portal order progress shared','Tender dates and EMD checked','Pipeline report updated'],
  bench:['Win rate','Quote-to-order cycle','Pipeline value','Order backlog','Customer retention'],
  erp:function(E){var c=E.crm||[],lead=c.filter(function(x){return['Won','Lost'].indexOf(x.Stage||'')<0}).length,won=c.filter(function(x){return x.Stage==='Won'}).length;return [['Open pipeline',lead,''],['Won orders',won,'good']]}},
 Maintenance:{ico:'🔧',c:'#495057',c2:'#868e96',tag:'PM compliance · breakdowns · spares · MTTR',
  k:[['Breakdown / PM open',['maintenance'],'open','Machines'],['PM schedule',['pm_schedule'],'open','Due'],['Spare requests',['spare_request'],'open','Waiting'],['Downtime reports (7 d)',['daily_report'],'7d','Logged'],['Repair tasks',['task'],'open','Open']],
  chk:['Critical machines checked at start of shift','Today’s PM tasks completed and signed','Breakdowns logged with start / end time','Spare stock of critical parts verified','Lubrication and safety interlocks checked','Pending repairs reviewed with Production'],
  bench:['PM compliance %','MTBF','MTTR','Planned vs unplanned downtime','Maintenance cost per asset'],
  erp:function(){return []}},
 Projects:{ico:'🏗️',c:'#2f9e44',c2:'#a9e34b',tag:'Site installation · snags · handover',
  k:[['Site reports today',['installation'],'today','Installation'],['Site visits',['site_visit'],'open','Planned'],['Snag items',['snag_list'],'open','To close'],['Handovers open',['handover'],'open','To customer'],['Daily progress today',['daily_report'],'today','Reported']],
  chk:['Site team, tools and material confirmed','Safety briefing held at site','Daily progress report filed','Snag list reviewed','Customer informed of progress','Handover documents prepared'],
  bench:['Schedule variance','Snag closure time','Site safety record','Handover on time'],
  erp:function(E){var p=E.pm||[],t=new Date().toISOString().slice(0,10),act=p.filter(function(x){return['Completed','Closed'].indexOf(x.Status||'')<0}),del=p.filter(function(x){return x.Status==='Delayed'||(x.End&&x.End<t&&x.Status!=='Completed')});return [['Active projects',act.length,''],['Delayed',del.length,del.length?'bad':'good']]}},
 Service:{ico:'🛠️',c:'#0c8599',c2:'#3bc9db',tag:'Service calls · AMC · warranty · complaints',
  k:[['Service calls open',['service_call'],'open','Customers waiting'],['AMC / warranty visits',['amc'],'open','Scheduled'],['Complaints',['customer_issue'],'open','Open'],['Spare requests',['spare_request'],'open','Waiting'],['Daily service report',['daily_report'],'today','Filed today']],
  chk:['New service calls assigned to engineers','Customers called back within the promised time','AMC visits planned for the week','Spares for pending calls arranged','Completed calls closed with sign-off','Complaint root causes shared with Quality'],
  bench:['First-time fix rate','Response time','Mean time to repair','AMC renewal rate','Customer satisfaction'],
  erp:function(){return []}},
 Common:{ico:'🏢',c:'#2463eb',c2:'#5c9dff',tag:'Hand-overs · actions · coordination',
  k:[['Handovers',['handover'],'open','Open'],['Cross-department actions',['task'],'open','Open'],['Weekly coordination',['weekly_report'],'7d','This week'],['Kaizen / 5S',['training'],'30d','Ideas']],
  chk:['Open actions reviewed','Hand-over written','Support requests answered'],bench:['Action closure time','Meeting follow-through'],erp:function(){return []}}
};
function cfg(dept){return D[deptName(dept)]||{ico:'🏢',c:'#2463eb',c2:'#5c9dff',tag:'Department workspace',k:[['Open work',['task','daily_report','weekly_report','handover'],'open','All types']],chk:['Open actions reviewed','Daily report filed','Handover written'],bench:['Action closure time'],erp:function(){return []},custom:1}}
window.DEPT_DESIGN=D;

/* ---------------- helpers ---------------- */
var OPEN=['Open','In Progress','Waiting'];
function ymd(d){return d.toISOString().slice(0,10)}
function inDays(x,n){var t=Date.now()-n*864e5,c=new Date(String(x.created_at||'').replace(' ','T')+'Z').getTime();return c>=t}
function pick(L,ks,mode){var td=ymd(new Date());return L.filter(function(x){if(ks.indexOf(x.kind)<0)return false;if(mode==='open')return OPEN.indexOf(x.status)>=0;if(mode==='today')return String(x.created_at||'').slice(0,10)===td;if(mode==='7d')return inDays(x,7);if(mode==='30d')return inDays(x,30);return true})}
function tone(L,ks,mode){var r=pick(L,ks,mode),td=ymd(new Date());if(mode==='today'||mode==='7d'||mode==='30d')return r.length?'good':'warn';var od=r.filter(function(x){return x.due_date&&x.due_date<td}).length;return od?'bad':r.length?'':'good'}
function ring(p,c){var C=2*Math.PI*34;return '<svg viewBox="0 0 80 80" width="86" height="86"><circle cx="40" cy="40" r="34" fill="none" stroke="rgba(255,255,255,.28)" stroke-width="8"/><circle cx="40" cy="40" r="34" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" stroke-dasharray="'+(C*p/100).toFixed(1)+' '+C.toFixed(1)+'" transform="rotate(-90 40 40)"/><text x="40" y="45" text-anchor="middle" fill="#fff" font-size="18" font-weight="800">'+p+'%</text></svg>'}
function chkKey(){return 'sky_chk_'+(ME&&ME.uid||'u')+'_'+ymd(new Date())}
function chkGet(){try{return JSON.parse(localStorage.getItem(chkKey())||'[]')}catch(e){return []}}
window.ddChk=function(i){var a=chkGet(),p=a.indexOf(i);if(p<0)a.push(i);else a.splice(p,1);try{localStorage.setItem(chkKey(),JSON.stringify(a))}catch(e){}var el=document.querySelector('#ddChk');if(el)el.outerHTML=chkHTML(cfg(DATA.department||ME.dept))};
function chkHTML(c){var a=chkGet(),n=c.chk.length,d=c.chk.filter(function(_,i){return a.indexOf(i)>=0}).length;return '<div id="ddChk"><div class="ddprog"><i style="width:'+Math.round(d/n*100)+'%"></i></div><small class="muted">'+d+' of '+n+' done today</small>'+c.chk.map(function(t,i){var on=a.indexOf(i)>=0;return '<label class="ddck'+(on?' on':'')+'"><input type="checkbox" '+(on?'checked':'')+' onchange="ddChk('+i+')"><span>'+esc(t)+'</span></label>'}).join('')+'</div>'}

var css=document.createElement('style');css.textContent='\
:root{--da:#2463eb;--da2:#5c9dff}\
.navbtn.active,.navbtn:hover{background:linear-gradient(90deg,color-mix(in srgb,var(--da) 55%,#0000),#ffffff10)!important;color:#fff!important}\
.navbtn.active{box-shadow:inset 3px 0 0 var(--da2)}\
.brand small{color:var(--da2)!important}\
.ddhero{position:relative;overflow:hidden;display:flex;align-items:center;gap:18px;flex-wrap:wrap;padding:22px 24px;border-radius:22px;color:#fff;margin-bottom:16px;background:linear-gradient(120deg,color-mix(in srgb,var(--da) 78%,#000) 0%,var(--da) 55%,var(--da2) 130%);box-shadow:0 16px 40px color-mix(in srgb,var(--da) 35%,transparent)}\
.ddhero:before{content:"";position:absolute;right:-70px;top:-90px;width:300px;height:300px;border-radius:50%;background:radial-gradient(circle,#ffffff38,transparent 70%)}\
.ddhero>*{position:relative}.ddhero .ddi{width:62px;height:62px;border-radius:18px;background:#ffffff26;display:grid;place-items:center;font-size:32px;box-shadow:inset 0 0 0 1px #ffffff40}\
.ddhero h2{margin:1px 0 3px;font-size:clamp(21px,3vw,29px);letter-spacing:-.4px}.ddhero .hs{font-size:12.5px;letter-spacing:.5px;opacity:.85}.ddhero .hd{opacity:.9;font-size:13px}\
.ddhero .sp{flex:1}.ddhero .acts{display:flex;gap:8px;flex-wrap:wrap}.ddhero button{background:#ffffff26;border:1px solid #ffffff55;color:#fff}.ddhero button.solid{background:#fff;color:#111;border-color:#fff}\
.ddhero .rg{text-align:center;font-size:11px;letter-spacing:.4px;opacity:.95}\
.ddk{display:grid;grid-template-columns:repeat(auto-fit,minmax(168px,1fr));gap:12px;margin-bottom:16px}\
.ddt{position:relative;background:#fff;border:1px solid var(--line);border-radius:18px;padding:14px 15px 13px;box-shadow:var(--shadow);overflow:hidden}\
.ddt:before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--da)}\
.ddt.good:before{background:#12b886}.ddt.warn:before{background:#f59f00}.ddt.bad:before{background:#e03131}\
.ddt span{display:block;font-size:12px;font-weight:700;color:var(--muted);letter-spacing:.2px}.ddt b{display:block;font-size:clamp(24px,2.4vw,32px);line-height:1.15;margin:3px 0 1px;font-variant-numeric:tabular-nums}\
.ddt small{color:var(--muted);font-size:11.5px}.ddt.bad b{color:#e03131}.ddt.warn b{color:#d9480f}\
.ddgrid{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:14px;margin-bottom:16px}.ddgrid>div{min-width:0}\
.ddh{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px}.ddh h2{margin:0;font-size:16.5px}.ddh .pill{background:color-mix(in srgb,var(--da) 14%,#fff);color:var(--da)}\
.ddact{display:grid;grid-template-columns:repeat(auto-fill,minmax(176px,1fr));gap:10px}\
.dda{display:flex;gap:11px;align-items:center;text-align:left;background:#f7f9fc;color:var(--ink);border:1px solid var(--line);border-radius:15px;padding:11px 12px;font-weight:650;transition:.15s;position:relative}\
.dda:hover{background:color-mix(in srgb,var(--da) 9%,#fff);border-color:color-mix(in srgb,var(--da) 45%,#fff);transform:translateY(-2px)}\
.dda .e{width:38px;height:38px;border-radius:12px;display:grid;place-items:center;font-size:19px;background:color-mix(in srgb,var(--da) 14%,#fff);flex:none}\
.dda em{font-style:normal;display:block;font-size:11px;font-weight:600;color:var(--muted);margin-top:1px}.dda .n{position:absolute;right:9px;top:8px;background:var(--da);color:#fff;border-radius:99px;font-size:11px;padding:1px 7px;font-weight:800}\
.ddpri .it{display:flex;gap:11px;align-items:flex-start;padding:10px 0;border-top:1px solid var(--line)}.ddpri .it:first-child{border-top:0;padding-top:0}\
.ddpri .dot{width:10px;height:10px;border-radius:50%;margin-top:6px;flex:none;background:#adb5bd}.ddpri .dot.bad{background:#e03131}.ddpri .dot.warn{background:#f59f00}.ddpri .dot.good{background:#12b886}\
.ddpri b{display:block;overflow-wrap:anywhere}.ddpri small{color:var(--muted)}.ddpri .bt{display:flex;gap:5px;margin-top:6px;flex-wrap:wrap}\
.ddsc .r{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 10px;margin-bottom:11px}.ddsc .r span{font-size:13px;font-weight:650;overflow-wrap:anywhere}.ddsc .r em{font-style:normal;color:var(--muted);font-size:12px}\
.ddsc .pb{grid-column:1/-1;height:8px;border-radius:99px;background:#edf1f7;overflow:hidden}.ddsc .pb i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,var(--da),var(--da2))}\
.ddck{display:flex;gap:10px;align-items:flex-start;padding:8px 2px;cursor:pointer;border-top:1px dashed var(--line)}.ddck input{width:18px;height:18px;margin-top:1px;accent-color:var(--da);flex:none}.ddck.on span{text-decoration:line-through;color:var(--muted)}\
.ddprog{height:8px;border-radius:99px;background:#edf1f7;overflow:hidden;margin-bottom:5px}.ddprog i{display:block;height:100%;background:#12b886;border-radius:99px;transition:width .3s}\
.ddb{display:flex;flex-wrap:wrap;gap:7px}.ddb span{background:color-mix(in srgb,var(--da) 11%,#fff);color:color-mix(in srgb,var(--da) 70%,#000);border-radius:99px;padding:5px 11px;font-size:12px;font-weight:650}\
.ddl{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px}.ddl div{border:1px solid var(--line);border-radius:14px;padding:10px 12px;background:#fbfcfe}.ddl span{display:block;font-size:12px;color:var(--muted);font-weight:650}.ddl b{font-size:20px}.ddl .bad b{color:#e03131}.ddl .warn b{color:#d9480f}.ddl .good b{color:#0b8a65}\
.ddboard{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}\
.ddd{border-radius:18px;padding:15px;color:#fff;position:relative;overflow:hidden;box-shadow:0 12px 28px #0000001f}.ddd:before{content:"";position:absolute;right:-30px;top:-40px;width:130px;height:130px;border-radius:50%;background:#ffffff24}\
.ddd .t{display:flex;align-items:center;gap:9px;font-weight:800;font-size:15px}.ddd .t i{font-style:normal;font-size:22px}.ddd .m{display:flex;gap:14px;margin-top:11px;font-size:12px}.ddd .m b{display:block;font-size:22px}.ddd .m span{opacity:.88}\
.ddd .pb{height:6px;background:#ffffff40;border-radius:9px;margin-top:11px;overflow:hidden}.ddd .pb i{display:block;height:100%;background:#fff;border-radius:9px}\
.ddd .st{position:absolute;right:12px;top:12px;font-size:10.5px;font-weight:800;background:#ffffff30;border-radius:99px;padding:3px 8px}\
@media(max-width:980px){.ddgrid{grid-template-columns:1fr}}@media(max-width:560px){.ddhero{padding:18px}.ddhero .rg{display:none}.ddk{grid-template-columns:repeat(2,minmax(0,1fr))}.ddact{grid-template-columns:1fr 1fr}}\
.bell{border-radius:14px!important;font-size:0!important;padding:9px 11px!important}.bell svg{width:20px;height:20px;stroke:currentColor;fill:none;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}\
';
document.head.appendChild(css);

/* ---------------- theme by department ---------------- */
function applyTheme(){var c=ME&&ME.role==='owner'?{c:'#2463eb',c2:'#5c9dff'}:cfg(DATA.department||ME&&ME.dept||'');document.documentElement.style.setProperty('--da',c.c);document.documentElement.style.setProperty('--da2',c.c2);var m=document.querySelector('meta[name=theme-color]');if(m)m.content=c.c}
if(typeof render==='function'){var _r=render;render=function(){try{applyTheme()}catch(e){}_r()}}

/* ---------------- department dashboard ---------------- */
function build(){
  var dept=DATA.department||ME.dept,c=cfg(dept),items=(DATA.items||[]).filter(function(x){return!x.is_demo}),td=ymd(new Date());
  var open=items.filter(function(x){return OPEN.indexOf(x.status)>=0}),od=open.filter(function(x){return x.due_date&&x.due_date<td}),pend=items.filter(function(x){return x.approval_status==='Pending'}),done=items.filter(function(x){return x.status==='Completed'});
  var pct=items.length?Math.round(done.length/items.length*100):0;
  var opts=(WORK[deptName(dept)]||WORK.Common);
  var tiles=c.k.map(function(k){var n=pick(items,k[1],k[2]).length,t=tone(items,k[1],k[2]);return '<div class="ddt '+t+'"><span>'+esc(k[0])+'</span><b>'+n+'</b><small>'+esc(k[3]||'')+'</small></div>'}).join('')
   +'<div class="ddt '+(od.length?'bad':'good')+'"><span>Overdue work</span><b>'+od.length+'</b><small>'+(od.length?'Needs attention':'All on time')+'</small></div>'
   +(ME.role==='dept_owner'?'<div class="ddt '+(typeof pendingForMe==='function'&&pendingForMe()?'warn':'good')+'"><span>Awaiting my approval</span><b>'+(typeof pendingForMe==='function'?pendingForMe():0)+'</b><small><a href="#" onclick="go(\'approvals\');return false">Open approvals</a></small></div>':'<div class="ddt '+(pend.length?'warn':'good')+'"><span>Sent for approval</span><b>'+pend.length+'</b><small>Waiting for Dept Owner</small></div>');
  var acts=opts.map(function(o){var n=items.filter(function(x){return x.kind===o[0]&&OPEN.indexOf(x.status)>=0}).length;return '<button class="dda" onclick="openItem(\''+o[0]+'\')"><span class="e">'+(KI[o[0]]||'📄')+'</span><span>'+esc(o[1])+'<em>'+(n?n+' open · tap to add':'Tap to add')+'</em></span>'+(n?'<span class="n">'+n+'</span>':'')+'</button>'}).join('');
  var rank={Critical:0,High:1,Normal:2,Low:3};
  var pri=open.slice().sort(function(a,b){var ao=a.due_date&&a.due_date<td?0:1,bo=b.due_date&&b.due_date<td?0:1;return ao-bo||(rank[a.priority]||2)-(rank[b.priority]||2)||String(a.due_date||'9').localeCompare(String(b.due_date||'9'))}).slice(0,6);
  var priH=pri.length?pri.map(function(x){var late=x.due_date&&x.due_date<td,t=late?'bad':(x.priority==='Critical'||x.priority==='High')?'warn':'';return '<div class="it"><span class="dot '+t+'"></span><div style="min-width:0"><b>'+(KI[x.kind]||'')+' '+esc(x.title)+'</b><small>'+esc(String(x.kind).replace(/_/g,' '))+' · '+esc(x.priority)+(x.due_date?' · due '+esc(x.due_date):'')+(late?' · OVERDUE':'')+'</small><div class="bt"><button class="small ghost" onclick="setStatus('+x.id+',\'In Progress\')">In progress</button><button class="small secondary" onclick="setStatus('+x.id+',\'Completed\')">✓ Complete</button></div></div></div>'}).join(''):'<div class="empty">🎉 Nothing open. Add work from the options above.</div>';
  var kinds=[];c.k.forEach(function(k){k[1].forEach(function(q){if(kinds.indexOf(q)<0)kinds.push(q)})});
  var sc=kinds.map(function(q){var a=items.filter(function(x){return x.kind===q});if(!a.length)return null;var d=a.filter(function(x){return x.status==='Completed'}).length;return {q:q,n:a.length,d:d,p:Math.round(d/a.length*100)}}).filter(Boolean).slice(0,6);
  var scH=sc.length?sc.map(function(s){return '<div class="r"><span>'+(KI[s.q]||'')+' '+esc(s.q.replace(/_/g,' '))+'</span><em>'+s.d+'/'+s.n+' closed · '+s.p+'%</em><div class="pb"><i style="width:'+s.p+'%"></i></div></div>'}).join(''):'<div class="empty">Closure scorecard fills as work items are created and completed.</div>';
  return {c:c,dept:dept,pct:pct,
   hero:'<section class="ddhero" id="ddHero"><div class="ddi">'+c.ico+'</div><div><div class="hs">'+esc(greetWord())+' · '+esc(String(ME.name||'').split(' ')[0]).toUpperCase()+(ME.role==='dept_owner'?' · DEPARTMENT OWNER':ME.role==='hr'?' · HR':'')+'</div><h2>'+esc(dept)+' Dashboard</h2><div class="hd">'+esc(c.tag)+' · '+new Date().toLocaleDateString(undefined,{weekday:'long',day:'numeric',month:'long'})+'</div></div><div class="sp"></div><div class="rg">'+ring(pct,c.c)+'<br>work closed</div><div class="acts"><button class="solid" onclick="openItem(\''+opts[0][0]+'\')">＋ '+esc(opts[0][1])+'</button><button onclick="replayGreeting()">🔊 Greeting</button></div></section>',
   body:'<div class="ddk" id="ddK">'+tiles+'</div>'
   +'<section class="card"><div class="ddh"><h2>⚡ Quick actions · '+esc(deptName(dept))+' work options</h2><span class="pill">'+opts.length+' options</span></div><div class="ddact">'+acts+'</div></section>'
   +'<div class="ddgrid"><div><section class="card ddpri"><div class="ddh"><h2>🎯 Priority board</h2><button class="small secondary" onclick="go(\'work\')">Open work board</button></div>'+priH+'</section>'
   +'<section class="card"><div class="ddh"><h2>🗄️ Live ERP registers</h2><span class="pill">Auto from ERP</span></div><div id="ddErp" class="ddl"><div class="muted">Loading…</div></div></section></div>'
   +'<div><section class="card ddsc"><div class="ddh"><h2>📊 Closure scorecard</h2><span class="pill">'+pct+'% overall</span></div>'+scH+'</section>'
   +'<section class="card"><div class="ddh"><h2>☑️ Today’s checklist</h2><span class="pill">'+new Date().toLocaleDateString(undefined,{day:'numeric',month:'short'})+'</span></div>'+chkHTML(c)+'</section>'
   +'</div></div>'};
}
async function fillErp(c){var el=document.getElementById('ddErp');if(!el)return;var E={};try{E=(await api('/api/all')).d||{}}catch(e){}var rows=[];try{rows=c.erp(E)}catch(e){}
  if(!rows.length){el.innerHTML='<div class="muted" style="grid-column:1/-1">No separate ERP register is linked to this department yet. Work items above drive this dashboard.</div>';return}
  el.innerHTML=rows.map(function(r){return '<div class="'+(r[2]||'')+'"><span>'+esc(r[0])+'</span><b>'+esc(r[1])+'</b></div>'}).join('')}
if(typeof deptHome==='function'){var _dh=deptHome;deptHome=function(){_dh();try{var app=$('#app'),B=build(),hero=app.querySelector('.hero');if(!hero)return;
  var sn=app.querySelectorAll('.snap');sn.forEach(function(s){var p=s.closest('section');if(p)p.remove()});
  var g=app.querySelector(':scope>.grid');if(g)g.remove();
  var two=app.querySelector('.two');if(two){var f=two.querySelector('section.card');if(f&&/work options/i.test(f.textContent.slice(0,80)))f.remove();two.style.gridTemplateColumns='1fr'}
  hero.outerHTML=B.hero;var h=document.getElementById('ddHero');var tmp=document.createElement('div');tmp.innerHTML=B.body;var last=h;while(tmp.firstChild){var n=tmp.firstChild;last.after(n);last=n}
  fillErp(B.c);
  /* v1.8.0: ONE dashboard only. The old LIVE card, the private-pad card and the 'recent activity' list repeat what the
     dashboard above already shows (private notes keep their own Sticky Notes page), so they are removed from the home page. */
  var gone=function(re){Array.prototype.slice.call(app.children).forEach(function(n){var h=n.querySelector&&n.querySelector('h2,h3');if(n.matches&&n.matches('section.card')&&h&&re.test(h.textContent))n.remove()})};
  var lp=document.getElementById('livePanel');if(lp)lp.remove();var pc=document.getElementById('padCard');if(pc)pc.remove();
  gone(/private pad/i);gone(/recent department activity/i);
  /* live-connection chip lives in the hero instead of a second KPI block */
  var hh=document.getElementById('ddHero');if(hh&&!hh.querySelector('.ddlive')){var lc=document.createElement('span');lc.className='ddlive';lc.innerHTML='<i id="liveDot" class="livedot"></i><span id="liveState"></span>';hh.appendChild(lc);if(typeof liveHead==='function')liveHead()}
  /* meetings + notice board side by side */
  var nb=null;Array.prototype.slice.call(app.children).forEach(function(n){var h=n.querySelector&&n.querySelector('h2,h3');if(n.matches&&n.matches('section.card')&&h&&/notice board|department notes/i.test(h.textContent))nb=n});
  var tw=app.querySelector('.two');if(tw&&nb){tw.style.gridTemplateColumns='repeat(auto-fit,minmax(320px,1fr))';tw.appendChild(nb)}
  }catch(e){console.error('dept dashboard',e)}}}

/* ---------------- owner: department health board ---------------- */
if(typeof ownerHome==='function'){var _oh=ownerHome;ownerHome=async function(){await _oh();try{var L=DATA.overview||[],app=$('#app'),hero=app.querySelector('.hero');if(!hero||!L.length)return;var td=0;
  var cards=L.map(function(x){var c=cfg(x.department),st=x.pending_approvals>0?'APPROVAL WAIT':x.today_reports>0?'REPORTED TODAY':'NO REPORT',tot=(x.open||0)+(x.week_reports||0)+1,p=Math.min(100,Math.round((x.week_reports||0)/Math.max(1,(x.week_reports||0)+(x.open||0))*100));
   return '<div class="ddd" style="background:linear-gradient(135deg,'+c.c+','+c.c2+')"><span class="st">'+st+'</span><div class="t"><i>'+c.ico+'</i>'+esc(x.department)+'</div><div class="m"><div><b>'+(x.open||0)+'</b><span>open</span></div><div><b>'+(x.pending_approvals||0)+'</b><span>approvals</span></div><div><b>'+(x.today_reports||0)+'</b><span>today</span></div><div><b>'+(x.month_reports||0)+'</b><span>month</span></div></div><div class="pb"><i style="width:'+p+'%"></i></div></div>'}).join('');
  var sec=document.createElement('section');sec.className='card';sec.id='ddBoard';sec.innerHTML='<div class="ddh"><h2>🏢 Department health board</h2><span class="pill">'+L.length+' departments</span></div><div class="ddboard">'+cards+'</div><p class="muted" style="margin:10px 0 0;font-size:12px">Bar = weekly reports against open actions. Department work details stay private to each department.</p>';
  hero.after(sec)}catch(e){console.error('owner board',e)}}}

/* ---------------- iPhone-style notifications for staff ---------------- */
function bellSvg(){return '<svg viewBox="0 0 24 24"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 8 3 8H3s3-1 3-8"/><path d="M10 21a2 2 0 0 0 4 0"/></svg>'}
var bb=$('#bellBtn');if(bb){var badge=$('#bellBadge');bb.innerHTML=bellSvg();bb.appendChild(badge)}
var host=$('#bellPanel');if(host){host.classList.add('ncen');host.classList.remove('bellpanel')}
if(window.IOSN){IOSN.install({appName:'Skyline ERP',icon:'/icon-192.png'})}
function navFor(n){var kind=n.kind||'';if(ME.role==='owner')return 'home';if(['approval','meeting_request'].indexOf(kind)>=0&&ME.role==='dept_owner')return 'approvals';if(kind.indexOf('meeting')===0)return 'meetings';if(kind.indexOf('md_')===0)return 'home';return 'work'}
window.drawBell=function(){var el=$('#bellPanel');if(!el||!window.IOSN)return;var items=(NOTIF.items||[]).map(function(n){return {id:n.id,title:n.title,body:n.body,kind:n.kind,at:n.created_at,unread:!n.is_read}});
  IOSN.centre(el,items,{onopen:function(it){openNotif(it.id,(NOTIF.items.filter(function(x){return x.id===it.id})[0]||{}).kind||'')},onclear:function(){markAllRead({stopPropagation:function(){}})},onremove:function(it){api('/api/dept/notifs/read',{id:it.id}).catch(function(){});NOTIF.items=NOTIF.items.filter(function(x){return x.id!==it.id});NOTIF.unread=NOTIF.items.filter(function(x){return!x.is_read}).length;setBadge();drawBell()},
   footer:('Notification' in window&&Notification.permission==='default')?{label:'Turn on desktop alerts',fn:function(){try{Notification.requestPermission().then(drawBell)}catch(e){}}}:null})};
window.toggleBell=function(ev){ev.stopPropagation();var p=$('#bellPanel');if(p.classList.contains('hide')){drawBell();p.classList.remove('hide')}else p.classList.add('hide')};
/* new notification -> banner from the top like iOS (replaces the old toast line) */
if(typeof pollNotifs==='function'){pollNotifs=async function(){clearTimeout(notifTimer);try{var r=await api('/api/dept/notifs');NOTIF=r;setBadge();if(lastNotifId===null)lastNotifId=r.max_id;else if(r.max_id>lastNotifId){var fresh=r.items.filter(function(x){return x.id>lastNotifId&&!x.is_read});lastNotifId=r.max_id;if(fresh.length){ding();var f=fresh[0];IOSN.banner({title:f.title,body:f.body+(fresh.length>1?'  (+'+(fresh.length-1)+' more)':''),kind:f.kind,logo:'/icon-192.png',onclick:function(){openNotif(f.id,f.kind)}});sysNotify(f);softRefresh()}}if(!$('#bellPanel').classList.contains('hide'))drawBell()}catch(e){}notifTimer=setTimeout(pollNotifs,document.hidden?45000:12000)}}
// first load: if there are unread items, show one summary banner after the greeting
setTimeout(function(){try{var n=NOTIF&&NOTIF.unread||0;if(n&&window.IOSN&&!sessionStorage.getItem('sky_unread_banner')){sessionStorage.setItem('sky_unread_banner','1');IOSN.banner({title:n+' unread notification'+(n>1?'s':''),body:(NOTIF.items.filter(function(x){return!x.is_read})[0]||{}).title||'Tap to view',kind:'info',logo:'/icon-192.png',onclick:function(){var p=$('#bellPanel');drawBell();p.classList.remove('hide')}})}}catch(e){}},2600);
})();
