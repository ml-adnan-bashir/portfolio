(()=>{
const field=id=>document.getElementById(id)
const form=field('requestForm'),day=field('day'),party=field('party'),schedule=field('schedule'),summary=field('summary')
const submit=form.querySelector('[type=submit]')
const quarter=900000,zone=5*3600000
const iso=t=>new Date(t+zone).toISOString().slice(0,10)
const format=options=>new Intl.DateTimeFormat('en-US',{timeZone:'Asia/Karachi',...options}).format
const date=format({day:'numeric',month:'short',year:'numeric'})
const time=format({hour:'numeric',minute:'2-digit'})
const label=t=>date(t)+' · '+time(t)
const launch='2026-12-21'
const quarters=()=>day.value===launch?16:68
const opening=()=>Date.parse(day.value+(day.value===launch?'T22':'T09')+':00:00+05:00')
const firstDay=()=>[launch,iso(Date.now()-2*3600000+quarter)].sort().pop()
const wa=message=>'https://wa.me/923379070337?text='+encodeURIComponent(message)
const plans=[
 {name:'1 game',slots:1,fee:150},
 {name:'2 games',slots:2,fee:300},
 {name:'4 games',slots:4,fee:600},
 {name:'4-player game',slots:2,fee:400,group:true}
]
let chosen=null,buttons=[],lastPlayers=party.value
const plan=()=>plans[form.elements.session.value]
function radio(id,name,value,title,html,checked){
 const l=document.createElement('label')
 l.innerHTML='<input type="radio" name="'+name+'" value="'+value+'" aria-label="'+title+'" '+(checked?'checked':'')+'><span>'+html+'</span>'
 field(id).append(l)
}
for(let i=1;i<=6;i++)radio('choices','table',i,'Table '+i,i,i===1)
plans.forEach((p,i)=>{
 const duration=p.slots*15+' min',fee='Rs '+p.fee+(p.group?' total':'')
 radio('packages','session',i,[p.name,duration,fee].join(', '),'<b>'+p.name+'</b>'+duration+'<em>'+fee+'</em>',i===0)
})
day.min=day.value=firstDay()
function build(){
 buttons=[]
 schedule.replaceChildren()
 field('felt').hidden=!day.value||!day.validity.valid
 if(field('felt').hidden){field('planDate').textContent='';field('guide').textContent='Choose a valid visit date.';return}
 const start=opening(),step=plan().slots,count=quarters()
 schedule.dataset.step=step
 field('guide').textContent=(count/step)+' slots · '+(step*15)+' minutes each. Times after midnight fall on '+date(start+count*quarter)+'.'
 field('planDate').textContent=date(start)+' · '+time(start)+' – 2:00 AM PKT'
 for(let i=0;i<count;i+=step){
  const b=document.createElement('button'),t=start+i*quarter,end=t+step*quarter
  b.type='button';b.dataset.index=i
  b.textContent=step===1?time(t):time(t)+' – '+time(end)
  b.setAttribute('aria-label',label(t)+' to '+(iso(t)===iso(end)?time(end):label(end)))
  b.addEventListener('click',()=>{chosen=i;render()})
  buttons.push(b);schedule.append(b)
 }
}
function details(){
 const p=plan(),players=party.value
 const t=opening()+chosen*quarter,end=t+p.slots*quarter
 const when=chosen===null?'Choose a start time':label(t)+' – '+(iso(t)===iso(end)?time(end):label(end))
 const info=['Table '+form.elements.table.value,p.name+' ('+p.slots*15+' min)',players+(players==='1'?' player':' players'),'Rs '+p.fee+' total'].join(' · ')
 return {info,when}
}
const api='https://striker-5-calendar.ml-adnan-bashir.chatgpt.site/calendar'
let inventory=[],loaded='',generation=0,busy=false,records=[]
const notice=field('notice'),tickets=field('tickets')
const table=()=>Number(form.elements.table.value)
const session=()=>Number(form.elements.session.value)
const key=()=>day.value+'-'+table()
const display=r=>label(r.start)+' – '+(iso(r.start)===iso(r.end)?time(r.end):label(r.end))+' PKT'
const stored='striker5-tickets-v1'
try{records=JSON.parse(localStorage.getItem(stored)||'[]').filter(r=>r.end>Date.now())}catch{}
function showTickets(){
 tickets.replaceChildren()
 records.filter(r=>r.end>Date.now()).forEach(r=>{
  const ticket=document.createElement('div'),info=document.createElement('div'),title=document.createElement('b'),line=document.createElement('p'),link=document.createElement('a')
  ticket.className='ticket'
  title.textContent='Booked · Table '+r.board+' · '+r.ref
  const sessionInfo=plans[r.plan].name+' · '+(r.end-r.start)/60000+' min · '+r.players+(r.players===1?' player':' players')
  line.textContent=display(r)+'\n'+sessionInfo+'\nRs '+r.fee
  link.textContent='Message the lounge ↗'
  link.href=wa(['*Striker 5 Snooker Lounge*','Booking '+r.ref,'','*Table:* '+r.board,'*When:* '+display(r),'*Session:* '+sessionInfo,'*Total:* Rs '+r.fee].join('\n'))
  link.target='_blank';link.rel='noopener'
  const pay=document.createElement('a');pay.href='#payment';pay.textContent='View Easypaisa QR ↓'
  info.append(title,line,pay);ticket.append(info,link);tickets.append(ticket)
 })
}
function render(){
 const now=Date.now(),start=opening(),slots=plan().slots
 const ready=loaded===key()
 const overlaps=i=>inventory.some(r=>r.start<start+(i+slots)*quarter&&r.end>start+i*quarter)
 const valid=i=>ready&&Number.isInteger(i)&&i>=0&&i%slots===0&&i+slots<=quarters()&&start+i*quarter>now&&!overlaps(i)
 if(!buttons.length||!valid(chosen))chosen=null
 buttons.forEach(b=>{
  const i=Number(b.dataset.index),taken=ready&&overlaps(i)
  b.classList.toggle('taken',taken)
  if(!b.dataset.label)b.dataset.label=b.getAttribute('aria-label')
  b.setAttribute('aria-label',b.dataset.label+(taken?' · Booked':''))
  b.disabled=busy||!valid(i)
  b.setAttribute('aria-pressed',String(i===chosen))
 })
 submit.disabled=busy||chosen===null
 submit.textContent=busy?'Booking…':'Confirm booking'
 const d=details()
 summary.textContent=d.info+'\n'+(!buttons.length?'Choose a valid visit date':!ready?'Checking availability…':busy?'Reserving your table…':!buttons.some(b=>!b.disabled)?'No starts left. Try another table, date or duration.':d.when)
}
async function sync(){
 if(busy)return
 const seq=++generation,k=key()
 if(loaded!==k){inventory=[];loaded='';render()}
 if(!buttons.length)return
 const start=opening(),end=start+quarters()*quarter,board=table()
 try{
  const res=await fetch(api+'?start='+start+'&board='+board,{cache:'no-store',signal:AbortSignal.timeout(12000)})
  if(!res.ok)throw Error()
  const rows=await res.json()
  if(seq!==generation||k!==key())return
  inventory=rows;loaded=k
  records=records.filter(r=>r.end>Date.now()&&(r.board!==board||r.start<start||r.start>=end||rows.some(v=>v.start===r.start&&v.end===r.end&&v.tag===r.tag)))
  saveTickets()
  if(notice.dataset.failed){notice.textContent='';delete notice.dataset.failed}
  const prev=chosen;render()
  if(prev!==null&&chosen===null)notice.textContent='That time is no longer available. Please pick another.'
 }catch{
  if(seq!==generation||k!==key())return
  loaded='';render();notice.dataset.failed='1'
  notice.textContent='Calendar unavailable. Retrying shortly. You can also contact the lounge on WhatsApp.'
 }
}
function saveTickets(){
 try{localStorage.setItem(stored,JSON.stringify(records))}catch{}
 showTickets()
}
function rebuild(){
 chosen=null;notice.textContent='';build();render();sync()
}
day.addEventListener('input',rebuild)
form.addEventListener('change',e=>{
 if(e.target.name==='session'){
  if(plan().group){lastPlayers=party.value;party.value='4'}
  else if(party.disabled)party.value=lastPlayers
  party.disabled=!!plan().group
  chosen=null;build()
 }
 if(e.target.name==='table'){rebuild();return}
 render()
})
let pending
form.addEventListener('submit',async e=>{
 e.preventDefault()
 if(busy)return
 render()
 if(chosen===null)return
 const data={board:table(),start:opening()+chosen*quarter,players:+party.value,plan:session()}
 const fingerprint=JSON.stringify(data)
 if(!pending||pending.fingerprint!==fingerprint)pending={fingerprint,token:crypto.randomUUID()}
 busy=true;generation++;notice.textContent=''
 const lock=[...form.querySelectorAll('input,select')].filter(el=>!el.disabled)
 lock.forEach(el=>el.disabled=true)
 render()
 try{
  const res=await fetch(api,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...data,token:pending.token}),signal:AbortSignal.timeout(15000)})
  if(res.status===409||res.status===400){
    notice.textContent='This time is no longer available. Select another slot.'
    pending=null;chosen=null;loaded='';return
  }
  if(!res.ok)throw Error()
  const row=await res.json()
  inventory.push(row);records=[row,...records.filter(r=>r.ref!==row.ref)]
  pending=null;chosen=null;saveTickets()
  tickets.scrollIntoView({block:'center'})
 }catch{
  notice.textContent='Confirmation could not be retrieved. Check with the lounge before booking again.'
 }finally{
  lock.forEach(el=>el.disabled=false);busy=false;render();sync()
 }
})
function refresh(){
 if(busy||document.hidden)return
 const min=firstDay()
 if(min!==day.min){day.min=min;if(day.value<min){day.value=min;chosen=null;build()}}
 render();sync()
}
build();showTickets();render();sync()
setInterval(refresh,15000)
document.addEventListener('visibilitychange',refresh)
})()
