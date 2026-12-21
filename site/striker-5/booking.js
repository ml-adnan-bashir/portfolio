(()=>{
const field=id=>document.getElementById(id)
const form=field('requestForm'), day=field('day'), start=field('startTime'), session=field('sessionType'), party=field('party'), summary=field('summary')
const half=1800000, zone=5*3600000
const iso=t=>new Date(t+zone).toISOString().slice(0,10)
const format=(t,opt)=>new Date(t).toLocaleString('en-US',{timeZone:'Asia/Karachi',...opt})
const date=t=>format(t,{day:'numeric',month:'short',year:'numeric'})
const time=t=>format(t,{hour:'numeric',minute:'2-digit'})
const label=t=>date(t)+' · '+time(t)
const midnight=()=>Date.parse(day.value+'T00:00:00+05:00')
for(let i=1;i<=6;i++){
 const l=document.createElement('label')
 l.innerHTML='<input type="radio" name="table" value="'+i+'" aria-label="Table '+i+'" '+(i===1?'checked':'')+'><span>'+i+'</span>'
 field('choices').append(l)
}
const firstDay=()=>['2027-01-01',iso(Date.now()-2*3600000)].sort().pop()
day.min=day.value=firstDay()
function populate(){
 day.min=firstDay()
 const previous=start.value
 start.replaceChildren(new Option('Choose time',''))
 if(!day.value||!day.validity.valid)return
 for(let i=18;i<=(session.value==='hour'?50:51);i++){
  const t=midnight()+i*half
  if(t<=Date.now())continue
  start.add(new Option(time(t)+(i>=48?' (+1 day)':''),String(i)))
 }
 if(previous)start.value=previous
 if(!start.value)start.selectedIndex=0
}
function details(){
 const table=form.elements.table.value,players=party.value,hour=session.value==='hour'
 const fee=hour?600:players==='4'?400:150
 const t=midnight()+Number(start.value)*half
 let when=start.value?label(t):'Choose your preferred time'
 if(start.value&&hour)when+=' – '+(iso(t)===iso(t+2*half)?time(t+2*half):label(t+2*half))
 return {t,when,info:'Table '+table+' · '+(hour?'One hour':'One game')+' · '+players+(players==='1'?' player':' players')+' · Rs '+fee+' total'}
}
function render(){
 const d=details()
 if(start.value)document.querySelector('.receipt').href='https://wa.me/923379070337?text='+encodeURIComponent('Hi Striker 5, please verify my attached Easypaisa receipt for '+d.info+' · '+d.when+' (Pakistan time).')
 else document.querySelector('.receipt').href='https://wa.me/923379070337?text='+encodeURIComponent('Hi Striker 5, please verify my attached Easypaisa receipt.')
 summary.textContent=d.info+'\n'+(start.options.length===1?'Choose a later visit date.':d.when)
}
form.addEventListener('change',e=>{
 if(e.target===day||e.target===session)populate()
 render()
})
form.addEventListener('submit',e=>{
 e.preventDefault()
 const d=details()
 if(!start.value||d.t<=Date.now()){populate();render();start.reportValidity();return}
 const message=['Hi Striker 5, is this table available?',d.info,d.when+' (Pakistan time)','Please confirm the slot and send your Easypaisa QR for advance payment.'].join('\n')
 window.open('https://wa.me/923379070337?text='+encodeURIComponent(message),'_blank','noopener,noreferrer')
})
populate();render()
})()
