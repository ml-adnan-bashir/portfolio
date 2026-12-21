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
const opening=()=>Date.parse(day.value+'T09:00:00+05:00')
const firstDay=()=>['2027-01-01',iso(Date.now()-2*3600000)].sort().pop()
const wa=message=>'https://wa.me/923379070337?text='+encodeURIComponent(message)
const plans=[
 {name:'1 game',slots:1,fee:150},
 {name:'2 games',slots:2,fee:300},
 {name:'4 games',slots:4,fee:600},
 {name:'4-player game',slots:1,fee:400,group:true}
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
 if(!day.value||!day.validity.valid){field('planDate').textContent='';return}
 const start=opening(), step=plan().slots
 schedule.dataset.step=step
 field('guide').textContent=(68/step)+' slots · '+(step*15)+' minutes each. Crossed-out slots have passed.' 
 field('planDate').textContent=date(start)+' · PKT'
 for(const periods of [[[0,12,'Morning'],[12,36,'Afternoon']],[[36,60,'Evening'],[60,68,'After midnight · '+date(start+60*quarter)]]]){
  const column=document.createElement('div')
  for(const [from,to,title] of periods){
   const h=document.createElement('h4')
   h.textContent=title
   const grid=document.createElement('div')
   grid.className='times'
   for(let i=from;i<to;i+=step){
    const b=document.createElement('button'),t=start+i*quarter
    const end=t+step*quarter
    b.type='button';b.dataset.index=i
    b.textContent=step===1?time(t):time(t)+' – '+time(end)
    b.setAttribute('aria-label',label(t)+' to '+(iso(t)===iso(end)?time(end):label(end)))
    b.addEventListener('click',()=>{chosen=i;render()})
    buttons.push(b);grid.append(b)
   }
   column.append(h,grid)
  }
  schedule.append(column)
 }
}
function details(){
 const p=plan(),players=party.value
 const t=opening()+chosen*quarter,end=t+p.slots*quarter
 const when=chosen===null?'Choose a start time':label(t)+' – '+(iso(t)===iso(end)?time(end):label(end))
 const info=['Table '+form.elements.table.value,p.name+' ('+p.slots*15+' min)',players+(players==='1'?' player':' players'),'Rs '+p.fee+' total'].join(' · ')
 return {info,when}
}
function render(){
 const now=Date.now(),start=opening(),slots=plan().slots
 const valid=i=>i>=0&&i+slots<=68&&start+i*quarter>now
 if(!buttons.length||!valid(chosen))chosen=null
 buttons.forEach(b=>{
  const i=Number(b.dataset.index)
  b.disabled=!valid(i)
  b.setAttribute('aria-pressed',String(i===chosen))

 })
 const d=details()
 submit.disabled=chosen===null
 field('amount').textContent=chosen===null?'Enter the amount agreed with the lounge.':'Selected total · Rs '+plan().fee+' — '+d.when+'. Pay only after the lounge confirms this slot.'
 summary.textContent=d.info+'\n'+(!buttons.length?'Choose a valid visit date':!buttons.some(b=>!b.disabled)?'No starts left for this session. Choose another date or duration.':d.when)
 document.querySelector('.contact').href=wa('Hi Striker 5, I would like to change or cancel my booking.'+(chosen===null?' I will send my original table, date and time.':' '+d.info+' · '+d.when+' (Pakistan time).')+' Please confirm the change.')
 document.querySelector('.receipt').href=wa('Hi Striker 5, please verify my attached Easypaisa receipt'+(chosen===null?'':' for '+d.info+' · '+d.when+' (Pakistan time)')+'.')
}
function refresh(){
 const min=firstDay()
 if(min!==day.min){day.min=min;if(day.value<min){day.value=min;chosen=null;build()}}
 render()
}
day.addEventListener('input',()=>{chosen=null;build();render()})
form.addEventListener('change',e=>{
 if(e.target===day){chosen=null;build()}
 if(e.target.name==='session'){
  if(plan().group){lastPlayers=party.value;party.value='4'}
  else if(party.disabled)party.value=lastPlayers
  party.disabled=!!plan().group
  if(chosen!==null&&chosen%plan().slots!==0)chosen=null
  build()
 }
 render()
})
form.addEventListener('submit',e=>{
 e.preventDefault();refresh()
 if(chosen===null)return
 const d=details()
 const message=['Hi Striker 5, is this table available?',d.info,d.when+' (Pakistan time)','Please confirm the table and amount before I pay through Easypaisa.'].join('\n')
 window.open(wa(message),'_blank','noopener,noreferrer')
})
build();render();setInterval(refresh,30000)
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()})
})()

const qrShare=document.getElementById('shareQR')
if(navigator.share){
 qrShare.hidden=false
 qrShare.onclick=async()=>{
  try{await navigator.share({title:'Striker 5 · Easypaisa QR',url:new URL('easypaisa.webp',location.href).href})}
  catch(e){if(e.name!=='AbortError')qrShare.hidden=true}
 }
}
