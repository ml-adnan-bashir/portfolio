function scatterGold(){
 sparks.replaceChildren()
 for(let j=0;j<93;j++){
 let s=document.createElement('i'),x=Math.random()*100,y=Math.random()*100
 if(x>5&&x<50&&y>21&&y<81)continue
 s.style.cssText='left:'+x+'%;top:'+y+'%;width:'+ (1+Math.random()*4)+'px;height:'+(2+Math.random()*10)+'px;transform:rotate('+Math.random()*180+'deg);opacity:'+(.2+Math.random()*.65)
 sparks.append(s)
}
}
scatterGold()
function tick(){
 let n=Math.ceil((Date.parse('2027-01-01T00:00:00+05:00')-Date.now())/1000)
 if(n<=0){until.textContent='HAPPY NEW YEAR';clock.textContent='2027';return}
 clock.innerHTML=[Math.floor(n/86400),Math.floor(n/3600)%24,Math.floor(n/60)%60,n%60].map((v,i)=>'<span>'+String(v).padStart(2,'0')+'<small>'+['DAYS','HOURS','MINS','SECS'][i]+'</small></span>').join('<b>:</b>')
}
tick();setInterval(tick,1000)
const fresh=()=>({points:[0,0],wins:[0,0],active:0,run:0})
let state=fresh(),historyList=[],names=['Player 1','Player 2']
try{({state,historyList,names}=JSON.parse(localStorage.striker5))}catch{}
function save(){try{localStorage.striker5=JSON.stringify({state,historyList,names})}catch{}}
function backup(){historyList.push(structuredClone(state))}
function change(kind,n){
 backup()
 if(kind==='pot'){state.points[state.active]+=n;state.run+=n}
 else{state.active=1-state.active;state.run=0;if(kind==='foul')state.points[state.active]+=n}
 draw()
}
function finish(){
 let [a,b]=state.points
 if(a===b)return alert('Scores are level. Play the deciding black before ending the frame.')
 let winner=+(b>a)
 if(!confirm('Award this frame to '+names[winner]+' and start the next one?'))return
 backup();state.wins[winner]++;state.points=[0,0];state.run=0;state.active=(state.wins[0]+state.wins[1])%2;draw()
}
function resetMatch(){if(confirm('Clear points and frames for both players?')){backup();state=fresh();draw()}}
function draw(){
 players.replaceChildren()
 names.forEach((name,i)=>{
 let d=document.createElement('div')
 d.className=state.active===i?'active':''
 d.innerHTML='<input maxlength="22" aria-label="Player '+(i+1)+' name"><strong>'+state.points[i]+'</strong>Frames won · '+state.wins[i]
 let input=d.firstChild;input.value=name;input.oninput=()=>{names[i]=input.value.trim()||'Player '+(i+1);save();statusText()}
 players.append(d)
 })
 statusText();undo.disabled=!historyList.length;fouls.hidden=true;save()
}
function statusText(){turn.textContent=names[state.active]+' to play · Break '+state.run}
;[1,2,3,4,5,6,7].forEach((c,i)=>{
 let b=document.createElement('button');b.textContent=i+1;b.style.backgroundColor=['#cf1525','#edbd1b','#178046','#93512c','#195dc3','#ee86a7','#090909'][i];b.style.color=[1,5].includes(i)?'black':'white';b.title=['Red','Yellow','Green','Brown','Blue','Pink','Black'][i]+' · '+(i+1);b.onclick=()=>change('pot',i+1);balls.append(b)
 if(i>=3){let f=document.createElement('button');f.textContent='+'+(i+1);f.onclick=()=>change('foul',i+1);fouls.append(f)}
})
draw()

const venueClips = document.querySelectorAll('.venue video')
for (const clip of venueClips) {
  clip.addEventListener('play', () => {
    for (const other of venueClips) if (other !== clip) other.pause()
  })
}

const facade = document.querySelector('.facade')
if ('IntersectionObserver' in window) {
  facade.classList.add('waiting')
  const reveal = new IntersectionObserver(entries => {
    if (!entries[0].isIntersecting) return
    facade.classList.remove('waiting')
    reveal.disconnect()
  }, {threshold:0.1})
  reveal.observe(facade)
}

const board = document.querySelector('#score')
const launcher = document.querySelector('#launchScore')
function syncBoard(){
  if(location.hash === '#scoreboard'){
    if(!board.open){
      venueClips.forEach(clip=>clip.pause())
      board.showModal()
    }
  }else if(board.open) board.close()
}
launcher.addEventListener('click',()=>{
  history.pushState({fromLounge:true},'', '#scoreboard')
  syncBoard()
  if(!document.fullscreenElement && document.documentElement.requestFullscreen){
    document.documentElement.requestFullscreen({navigationUI:'hide'}).catch(()=>{})
  }
})
function leaveBoard(){
  if(document.fullscreenElement) document.exitFullscreen().catch(()=>{})
  if(history.state?.fromLounge) history.back()
  else {
    history.replaceState(null,'',location.pathname+location.search)
    syncBoard()
  }
}
board.addEventListener('cancel',e=>{e.preventDefault();leaveBoard()})
board.addEventListener('close',()=>{
  if(document.fullscreenElement) document.exitFullscreen().catch(()=>{})
  launcher.focus({preventScroll:true})
})
document.querySelector('#leaveScore').addEventListener('click',leaveBoard)
window.addEventListener('hashchange',syncBoard)
syncBoard()

;(()=>{
 const scene=document.querySelector('#breakScene')
 const replay=document.querySelector('#replayBreak')
 const reduce=matchMedia('(prefers-reduced-motion: reduce)')
 let frame
 function roll(){
   cancelAnimationFrame(frame)
   const doc=scene.contentDocument
   const svg=doc?.documentElement
   if(!svg?.pauseAnimations)return
   if(reduce.matches){svg.pauseAnimations();return}
   // Reset both the CSS rack sequence and the SVG's projected number.
   for(const animation of doc.getAnimations()){animation.currentTime=0;animation.play()}
   svg.pauseAnimations()
   svg.setCurrentTime(0)
   const start=performance.now()
   function spin(now){
     const elapsed=Math.max(0,(now-start)/1000)
     const u=Math.min(1,elapsed/2.5)
     // Integrate 1 + 1.8(1-u)^2 revolutions/sec; hand off at exactly 1 rev/sec.
     svg.setCurrentTime(elapsed+1.5*(1-(1-u)**3))
     if(u<1)frame=requestAnimationFrame(spin)
     else svg.unpauseAnimations()
   }
   frame=requestAnimationFrame(spin)
 }
 scene.addEventListener('load',roll)
 if(scene.contentDocument?.documentElement?.localName==='svg')roll()
 // Track the five's projected circle, including during the opening sequence.
 let taps=[]
 replay.addEventListener('click',event=>{
   const doc=scene.contentDocument
   const face=doc?.querySelector('#five circle[fill="url(#enamel)"]')?.getBoundingClientRect()
   const box=scene.getBoundingClientRect()
   const hit=event.detail>0 && face?.width>0 && Math.hypot(
     event.clientX-box.left-face.left-face.width/2,
     event.clientY-box.top-face.top-face.height/2
   )<=face.width/2
   if(!hit){
     taps=[]
     scatterGold()
     roll()
     return
   }
   const now=performance.now()
   taps=taps.filter(t=>now-t<1000)
   taps.push(now)
   if(taps.length===3){
     taps=[]
     doc.documentElement.classList.toggle('pool-mode')
   }
 })
 reduce.addEventListener('change',roll)
})()
