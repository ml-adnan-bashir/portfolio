
const pages=Array.from(document.querySelectorAll('.page'));
const nav=document.querySelectorAll('nav a');
// Keep the artwork mounted. Section changes replace only the introduction text.
const hero=document.createElement('div');
hero.className='intro';
const artwork=document.querySelector('.seal');
artwork.before(hero);
hero.append(artwork);
const main=hero.closest('main');
const stage=artwork.querySelector('.mandala-stage');
// The artwork itself is a native button, separate from the magnifier.
const mandalaButton=artwork.querySelector('.mandala-art');
const motion=matchMedia('(prefers-reduced-motion: reduce)');
const brand=document.querySelector('header .brand');
const signature=brand.querySelector('.signature');
const aboutName=document.querySelector('#about .about-name');
const menuButton=document.querySelector('.menu-toggle');
const mobileNav=matchMedia('(max-width:720px)');
function setPortfolioMenu(open){
 menuButton.setAttribute('aria-expanded',String(open));
}
menuButton.addEventListener('click',()=>setPortfolioMenu(menuButton.getAttribute('aria-expanded')!=='true'));
mobileNav.addEventListener('change',()=>setPortfolioMenu(false));
document.addEventListener('keydown',event=>{
 if(event.key==='Escape' && menuButton.getAttribute('aria-expanded')==='true'){
  setPortfolioMenu(false);
  menuButton.focus();
 }
});
document.addEventListener('click',event=>{
 if(!event.target.closest('.menu-toggle') && menuButton.getAttribute('aria-expanded')==='true'){
  setPortfolioMenu(false);
 }
});
let signatureMove=null;
function settleSignature(){
 if(!signatureMove)return;
 signatureMove.cancel();
 signatureMove=null;
 signature.parentElement.style.removeProperty('width');
 signature.parentElement.style.removeProperty('height');
 signature.classList.remove('in-transit');
 signature.style.removeProperty('left');
 signature.style.removeProperty('top');
}
function moveSignature(from){
 const to=signature.getBoundingClientRect();
 if(!to.width||!from.width||from.bottom<=0||from.top>=innerHeight)return;
 // Keep the destination's space while the single signature crosses the header
 // rule. Fixed positioning takes it outside the mandala's clipping region.
 const slot=signature.parentElement;
 const bounds=slot.getBoundingClientRect();
 slot.style.width=bounds.width+'px';
 slot.style.height=bounds.height+'px';
 signature.style.left=to.left+'px';
 signature.style.top=to.top+'px';
 signature.classList.add('in-transit');
 // Sample a curved path from the current visible position, even on reversal.
 const frames=Array.from({length:25},(_,i)=>{
  const t=i/24;
  const x=(from.left-to.left)*(1-t);
  const lift=Math.min(38,Math.abs(from.top-to.top)*.2);
  const y=(from.top-to.top)*(1-t)-4*lift*t*(1-t);
  const scale=1+(from.width/to.width-1)*(1-t);
  return {transform:`translate(${x}px,${y}px) scale(${scale})`};
 });
 signatureMove=signature.animate(frames,{duration:440,easing:'cubic-bezier(.36,0,.18,1)'});
 signatureMove.onfinish=event=>{if(event.target===signatureMove)settleSignature()};
}
window.addEventListener('resize',settleSignature);
window.addEventListener('scroll',()=>{if(window.scrollY)settleSignature()},{passive:true});
let travel=null;
function stopTravel(){
 if(!travel)return;
 travel.cancel();
 travel=null;
 main.classList.remove('mandala-moving');
}
// Move the full disc between layouts. Its inner SVG keeps its rotation angle.
function moveMandala(from){
 const to=stage.getBoundingClientRect();
 if(!from.width||!to.width)return;
 const dx=from.left-to.left+(from.width-to.width)/2;
 const dy=from.top-to.top+(from.height-to.height)/2;
 main.classList.add('mandala-moving');
 travel=stage.animate([
  {transform:`translate(${dx}px,${dy}px) scale(${from.width/to.width})`},
  {transform:'none'}
 ],{duration:280,easing:'cubic-bezier(.4,0,.2,1)'});
 travel.onfinish=event=>{if(event.target===travel)stopTravel()};
}
const paused={home:false,corner:false};
function motionGroup(){return hero.dataset.section==='home'?'home':'corner'}
function showMotion(){
 const stopped=paused[motionGroup()];
 document.body.classList.toggle('still',stopped);
 mandalaButton.setAttribute('aria-label',stopped?'Resume mandala rotation':'Pause mandala rotation');
}
function useMotionPreference(){
 if(motion.matches){stopTravel();settleSignature()}
 paused.home=paused.corner=motion.matches||document.body.dataset.paused==='true';
 showMotion();
}
useMotionPreference();
motion.addEventListener('change',useMotionPreference);
mandalaButton.addEventListener('click',event=>{
 // A mouse drag or tap while inspecting should only move the lens.
 if(event.detail && artwork.classList.contains('inspect-mandala'))return;
 const group=motionGroup();
 paused[group]=!paused[group];
 showMotion();
});
const introductions=new Map(pages.map(page=>{
 const wrapper=page.querySelector('.intro');
 const copy=wrapper.firstElementChild;
 wrapper.remove();
 return [page,copy];
}));
const projectDestinations=new Map();
for(const page of pages.filter(page=>page.id.startsWith('project-'))){
 const resource=page.querySelector('a.tile[href]:not([href^="#"])');
 if(resource)projectDestinations.set(page.id,resource.href);
}
for(const link of document.querySelectorAll('a[href^="#project-"]')){
 const destination=projectDestinations.get(link.hash.slice(1));
 if(destination)link.href=destination;
}
function route(){
 setPortfolioMenu(false);
 const parts=location.hash.slice(1).split('/');
 const legacyCourse=parts[0]==='cybercraft'||(parts[0]==='lecture-apps'&&parts[1]==='course-cybercraft');
 const destination=legacyCourse?document.querySelector('header .cybercraft-tab')?.href:projectDestinations.get(parts[0]);
 if(destination){location.replace(destination);return}
 const aliases={'reading-room':'handouts','app-store':'apps','study-shelf':'handouts',papers:'research',publications:'research','miscellaneous-apps':'misc-apps',journey:'about',mathematics:'research',projects:'all-projects',exploration:'apps',almari:'apps','apps-almari':'apps'};
 const id=Object.hasOwn(aliases,parts[0])?aliases[parts[0]]:parts[0]||'home';
 if(parts[0]==='journey')parts[1]='journey';
 if(['papers','publications'].includes(parts[0]))parts[1]='papers';
 const current=pages.find(page=>page.id===id)||pages[0];
 const was=hero.dataset.section;
 const nameSlot=current.id==='about'?aboutName:brand;
 const movingName=signature.parentElement!==nameSlot;
 // The sidebar remains available even when the signature has scrolled offscreen.
 if(movingName && !parts[1] && window.scrollY)window.scrollTo(0,0);
 const nameFrom=movingName&&was&&!motion.matches&&signature.animate?signature.getBoundingClientRect():null;
 if(movingName){
  settleSignature();
  nameSlot.append(signature);
  brand.inert=nameSlot!==brand;
 }
 const changingPosition=was && (was==='home')!==(current.id==='home');
 // Measure before cancelling so a quick reversal starts at the visible position.
 const from=changingPosition&&!motion.matches&&stage.animate?stage.getBoundingClientRect():null;
 if(from){
  if(from.bottom<=0)from.y+=window.scrollY;
  stopTravel();
 }
 pages.forEach(page=>page.classList.toggle('active',page===current));
 const copy=introductions.get(current);
 if(hero.firstElementChild!==copy){
  if(hero.firstElementChild===artwork)hero.prepend(copy);
  else hero.firstElementChild.replaceWith(copy);
 }
 hero.dataset.section=current.id;
 showMotion();
 const parent={'research-apps':'apps','lecture-apps':'apps','misc-apps':'apps','all-projects':'apps'};
 const section=parent[current.id]||current.id;
 nav.forEach(link=>{if(link.hash==='#'+section)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current')});
 document.title=current.id==='about'?'About · ADNAN BASHIR':current.dataset.title+' · ADNAN BASHIR';
 if(location.hash)copy.querySelector('h1').focus({preventScroll:true});
 const target=parts[1] && document.getElementById(parts[1]);
 if(target && current.contains(target)){
  settleSignature();
  stopTravel();
  target.scrollIntoView();
 }else{
  window.scrollTo(0,0);
  // Clear the last scroll zoom before measuring the Home layout.
  if(current.id==='home')stage.style.removeProperty('--scroll-scale');
  if(from)moveMandala(from);
  if(nameFrom)moveSignature(nameFrom);
 }
}
// Atlas order is stable across the App Store, its collections and the daily feature.
// Entries also identify the independent turntables in ajrak/objects.
const decorateStoreTile = (() => {
  const artwork = new Map([
    ['lecture-apps/cs-344/activity1.html', 'search'],
    ['apps/wg-edu/index.html', 'vpn'],
    ['research-apps/segstream/index.html', 'signal'],
    ['apps/non-necessarily/crossword.html', 'crossword'],
    ['apps/non-necessarily/cloud.html', 'words'],
    ['lecture-apps/cy-752/activity1.html', 'controls'],
    ['lecture-apps/cy-752/CY752_Week14_Visual_Lab.html', 'shield'],
    ['lecture-apps/cy-752/activity2.html', 'warning'],
    ['lecture-apps/cy-752/Quiz-Three.html', 'tools'],
    ['apps/raftar/index.html', 'gauge'],
    ['lecture-apps/cs-260/CS260_Routing_Lab.html', 'router'],
    ['apps/blackbone/index.html', 'medkit'],
    ['apps/NCSA/ncsa_4.html', 'academy'],
    ['apps/bashir-benchmark/index.html', 'trophy'],
    ['apps/net-simulator/index.html', 'calculator'],
    ['lecture-apps/cs-260/CS260_Network_Plane_Explorer_Visualizer.html', 'planes'],
    ['lecture-apps/cs-260/CS260_Practice.html', 'ethernet'],
    ['lecture-apps/cs-344/CS344_Week14.html', 'neurons'],
    ['lecture-apps/cs-344/CS344_Neural_Networks_Tutorial.html', 'chip'],
    ['research-apps/olinear.html', 'trend'],
    ['lecture-apps/cs-260/activity1.html', 'parcel'],
    ['lecture-apps/cs-260/activity2.html', 'filter'],
    ['lecture-apps/cs-260/CS260_Week_14.html', 'globe'],
    ['lecture-apps/cs-344/CS344_Robot_Lab.html', 'robot'],
    ['lecture-apps/cs-344/CS344_Quiz.html', 'sequence'],
    ['striker-5/index.html', 'striker'],
    ['apps/zarb/index.html', 'metronome'],
    ['lecture-apps/cs-344/CS344_Last_Shuttle.html', 'shuttle'],
    ['apps/urdu-cloud/index.html', 'urdu'],
    ['#lecture-apps', 'lecture'],
    ['#misc-apps', 'misc'],
    ['#research-apps', 'research'],
  ].map(([href, name], slot) => [href, {name, slot}]));
  const visible = new Set();
  const pending = new WeakMap();

  function sync(tile) {
    const name = tile.dataset.object;
    const animate = name && name !== 'striker' && visible.has(tile) &&
        !motion.matches && !document.hidden;
    if (!animate || pending.get(tile)?.name !== name) {
      pending.delete(tile);
      tile.style.removeProperty('--turntable');
    }
    if (!animate || pending.has(tile)) return;
    // Keep the still visible while loading. A slow or missing WebP must not leave a gap.
    const image = new Image();
    const request = {name, image};
    pending.set(tile, request);
    image.onload = () => {
      if (pending.get(tile) === request) {
        tile.style.setProperty('--turntable', 'url("' + image.src + '") center / contain');
      }
    };
    image.onerror = () => {
      if (pending.get(tile) === request) pending.delete(tile);
    };
    image.src = 'ajrak/objects/' + name + '.webp';
  }
  const observer = 'IntersectionObserver' in window && new IntersectionObserver(entries => {
    for (const {target, isIntersecting} of entries) {
      if (isIntersecting) visible.add(target);
      else visible.delete(target);
      sync(target);
    }
  });
  const refresh = () => visible.forEach(sync);
  motion.addEventListener('change', refresh);
  document.addEventListener('visibilitychange', refresh);

  function decorate(tile) {
    const spec = artwork.get(tile.getAttribute('href'));
    if (spec) {
      tile.dataset.object = spec.name;
      const col = spec.slot % 6, row = Math.floor(spec.slot / 6);
      tile.style.setProperty('--still-at', (col * 20) + '% ' + (row * 20) + '%');
      if (observer) observer.observe(tile);
    } else {
      // New uploads retain their own SVG until a model is available.
      delete tile.dataset.object;
      tile.style.removeProperty('--still-at');
      if (observer) observer.unobserve(tile);
      visible.delete(tile);
    }
    sync(tile);
  }
  document.querySelectorAll(':is(#apps,#all-projects,#research-apps,#lecture-apps,#misc-apps) .grid .tile').forEach(decorate);
  return decorate;
})();

// Capture the published order before a visitor's sort preference is applied.
(() => {
  // A repeatable shuffle for each full pass through the App Store.
  // Index by calendar day in Karachi, independent of the visitor's time zone.
  function karachiDay(date) {
    const parts = new Intl.DateTimeFormat('en-US', {
      timeZone:'Asia/Karachi', year:'numeric', month:'numeric', day:'numeric'
    }).formatToParts(date);
    const field = part => Number(parts.find(x => x.type === part).value);
    return Date.UTC(field('year'),field('month')-1,field('day'))/86400000;
  }

  function pickIndex(date, count) {
    if (count < 2) return count - 1;
    const day = karachiDay(date);
    const cycle = Math.floor(day / count);
    const position = day - cycle * count;
    function deck(round) {
      let seed = Math.imul(0x9e3779b1,round+17) >>> 0;
      const order = Array.from({length:count},(_,n) => n);
      for(let i=count-1;i>0;i--) {
        seed = (Math.imul(1664525,seed)+1013904223)>>>0;
        const j = Math.floor((i+1)*seed/4294967296);
        [order[i],order[j]] = [order[j],order[i]];
      }
      return order;
    }
    if (count === 2) return position;
    const order = deck(cycle);
    if (order[0] === deck(cycle-1)[count-1]) [order[0],order[1]] = [order[1],order[0]];
    return order[position];
  }

  const catalog = [...document.querySelectorAll('#all-projects .grid a.tile[href]')];
  const featured = document.querySelector('#daily');
  if (!featured || !catalog.length) return;
  let chosen;
  function refreshPick() {
    const source = catalog[pickIndex(new Date(),catalog.length)];
    if (!source || source===chosen) return;
    chosen = source;
    featured.setAttribute('href', source.getAttribute('href'));
    decorateStoreTile(featured);
    featured.querySelector('strong').textContent=source.querySelector('strong').textContent;
    featured.querySelector('small').textContent=source.querySelector('small')?.textContent ||
      (source.href.includes('/lecture-apps/')?'Lecture Apps':'Miscellaneous Apps');
    const icon = source.querySelector('.app-icon');
    if (icon) featured.querySelector('.app-icon').replaceWith(icon.cloneNode(true));
  }
  refreshPick();
  function schedulePick() {
    const now = new Date();
    const next = (karachiDay(now)+1)*86400000 - 5*3600000;
    setTimeout(()=>{refreshPick();schedulePick()}, Math.max(1000,next-now.getTime()+100));
  }
  schedulePick();
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)refreshPick()});
  window.addEventListener('pageshow',refreshPick);
})();

// Reorder the real cards so keyboard navigation follows the visible order.
// Papers use their publication year. Apps and course PDFs use Git upload order.
for(const select of document.querySelectorAll('.upload-sort')){
 const page=select.closest('.page');
 const papers=page.id==='research';
 const key='adnan-portfolio.sort.'+(papers?'publications':page.id);
 const byTitle=new Intl.Collator('en',{sensitivity:'base',numeric:true});
 const label=node=>node.querySelector('strong,h2').textContent.trim();
 function sortCards(){
  const mode=select.value;
  const ascending=mode==='oldest';
  const rank=node=>Number(papers?node.dataset.publicationYear:(ascending&&node.dataset.oldest)||node.dataset.uploadRank);
  const compare=(a,b)=>{
   const title=byTitle.compare(label(a),label(b));
   if(mode==='az'||mode==='za')return mode==='az'?title:-title;
   const x=rank(a),y=rank(b);
   if(!x||!y)return (y-x)||title;
   return (ascending?x-y:y-x)||title;
  };
  for(const grid of page.querySelectorAll('.grid,.shelf-grid,.research-pdfs')){
   const cards=[...grid.children].filter(card=>card.hasAttribute(papers?'data-publication-year':'data-upload-rank'));
   if(!cards.length)continue;
   cards.sort(compare);
   grid.append(...cards);
   const group=grid.closest('.course-group');
   if(group)group.dataset.uploadRank=rank(cards[0]);
  }
  const groups=page.querySelector('.course-groups');
  if(groups){
   const jumps=page.querySelector('.course-jump');
   const links=new Map([...jumps.children].map(a=>[a.hash.split('/').pop(),a]));
   const courses=[...groups.children].sort(compare);
   groups.append(...courses);
   jumps.append(...courses.map(group=>links.get(group.querySelector('h2').id)));
  }
 }
 try{
  const saved=localStorage.getItem(key);
  if([...select.options].some(o=>o.value===saved))select.value=saved;
 }catch{}
 sortCards();
 select.addEventListener('change',()=>{
  sortCards();
  try{localStorage.setItem(key,select.value)}catch{}
 });
}
window.addEventListener('hashchange',route);route();
window.addEventListener('pageshow',event=>{
 if(location.hash&&!event.persisted)requestAnimationFrame(route);
});
const affiliationCards=document.querySelectorAll('.aff-card');
function clearPinned(){affiliationCards.forEach(card=>card.setAttribute('aria-pressed','false'))}
document.addEventListener('click',event=>{
 const card=event.target.closest('.aff-card');
 const pinned=card?.getAttribute('aria-pressed')==='true';
 clearPinned();
 if(card&&!pinned)card.setAttribute('aria-pressed','true');

});
document.addEventListener('keydown',event=>{
 if(event.key==='Escape'){clearPinned()}
});
window.addEventListener('hashchange',clearPinned);
const seal=stage.closest('.seal');
const loupe=stage.querySelector('.detail-lens');
const inspectButton=stage.querySelector('.detail-toggle');
let lensX=.5,lensY=.5;
const within=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
function placeLens(){
 if(!seal.classList.contains('inspect-mandala'))return;
 const size=stage.clientWidth,diameter=loupe.clientWidth+2*loupe.clientLeft;
 if(!size||!diameter)return;
 const left=within(lensX*size-diameter/2,0,size-diameter);
 const top=within(lensY*size-diameter/2,0,size-diameter);
 loupe.style.left=left+'px';loupe.style.top=top+'px';
 // Keep the point under the pointer aligned, including at the rim of the artwork.
 const unit=504/size/3;
 const vx=(lensX-.5)*504-(lensX*size-left-loupe.clientLeft)*unit;
 const vy=(lensY-.5)*504-(lensY*size-top-loupe.clientTop)*unit;
 loupe.setAttribute('viewBox',[vx,vy,loupe.clientWidth*unit,loupe.clientHeight*unit].join(' '));
}
const rotatingMandala=stage.querySelector('.mandala');
const magnifiedPrint=loupe.querySelector('use');
let lensFrame=0;
function syncLensRotation(){
 const matrix=new DOMMatrix(getComputedStyle(rotatingMandala).transform);
 magnifiedPrint.setAttribute('transform',`matrix(${matrix.a} ${matrix.b} ${matrix.c} ${matrix.d} 0 0)`);
 lensFrame=requestAnimationFrame(syncLensRotation);
}
function inspect(enabled){
 cancelAnimationFrame(lensFrame);
 seal.classList.toggle('inspect-mandala',enabled);
 inspectButton.setAttribute('aria-pressed',String(enabled));
 if(enabled){
  syncLensRotation();
  lensX=.5;lensY=.5;placeLens();
 }
}
inspectButton.addEventListener('click',()=>inspect(!seal.classList.contains('inspect-mandala')));
function pointAt(event){
 if(!seal.classList.contains('inspect-mandala')||event.target.closest('.detail-toggle'))return;
 const r=stage.getBoundingClientRect();
 lensX=within((event.clientX-r.left)/r.width,0,1);
 lensY=within((event.clientY-r.top)/r.height,0,1);
 placeLens();
}
stage.addEventListener('pointerdown',event=>{
 if(seal.classList.contains('inspect-mandala')&&!event.target.closest('.detail-toggle')){
  stage.setPointerCapture(event.pointerId);pointAt(event);
 }
});
stage.addEventListener('pointermove',pointAt);
inspectButton.addEventListener('keydown',event=>{
 if(!seal.classList.contains('inspect-mandala'))return;
 const steps={ArrowUp:[0,-.04],ArrowDown:[0,.04],ArrowLeft:[-.04,0],ArrowRight:[.04,0]};
 const step=steps[event.key];
 if(step){event.preventDefault();lensX=within(lensX+step[0],0,1);lensY=within(lensY+step[1],0,1);placeLens()}
});
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&seal.classList.contains('inspect-mandala')){inspect(false);inspectButton.focus()}});
window.addEventListener('hashchange',()=>inspect(false));
new ResizeObserver(placeLens).observe(stage);
// Scale the frame independently of the artwork's continuous rotation.
let scrollFrame=0;
function renderScrollZoom(){
 scrollFrame=0;
 const progress=within(window.scrollY/Math.max(stage.clientHeight,1),0,1);
 stage.style.setProperty('--scroll-scale',String(1-.12*progress));
}
function queueScrollZoom(){
 if(!scrollFrame)scrollFrame=requestAnimationFrame(renderScrollZoom);
}
window.addEventListener('scroll',queueScrollZoom,{passive:true});
window.addEventListener('resize',queueScrollZoom);
window.addEventListener('hashchange',queueScrollZoom);
renderScrollZoom();

document.querySelector('.skip-link').addEventListener('click',event=>{event.preventDefault();document.querySelector('main').focus()});

// Combine the category filter and the text search on Reading Room only.
(() => {
 const input=document.getElementById('shelf-search');
 if(!input)return;
 const count=document.getElementById('shelf-count');
 const items=Array.from(document.querySelectorAll('#handouts .shelf-card'));
 const words=value=>value.toLocaleLowerCase().replace(/[_-]/g,' ').trim();
 const catalog=items.map(card=>[card,words([...card.querySelector('.shelf-copy').children].map(el=>el.textContent).join(' '))]);
 const buttons=Array.from(document.querySelectorAll('#handouts [data-filter]'));
 const empty=document.getElementById('shelf-empty');
 let category='all';
 function filterShelf(){
  const terms=words(input.value).split(/\s+/);
  let visible=0;
  for(const [card,label] of catalog){
   card.hidden=(category!=='all'&&card.dataset.category!==category)||!terms.every(term=>label.includes(term));
   if(!card.hidden)visible++;
  }
  count.textContent=visible+' PDF'+(visible===1?'':'s');
  empty.hidden=visible>0;
  if(!visible)empty.textContent=words(input.value)?'No matching PDFs. Try a different title or category.':'No PDFs in this category yet.';
 }
 for(const button of buttons)button.addEventListener('click',()=>{
  category=button.dataset.filter;
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  filterShelf();
 });
 input.addEventListener('input',filterShelf);
})();

// Search the rendered public catalog and document links without sending queries to a server.
(() => {
 const home=introductions.get(document.getElementById('home'));
 const input=home.querySelector('#portfolio-search');
 if(!input)return;
 const results=home.querySelector('#search-results'),status=home.querySelector('#search-status'),clear=home.querySelector('#search-clear');
 const searchable=new Map();
 const normal=value=>String(value||'').normalize('NFKD').toLocaleLowerCase().replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9\u0600-\u06ff]+/g,' ').replace(/\bweek(?=\d)/g,'week ').trim();
 const add=(title,href,category,keywords='')=>{
  if(!title||!href)return;
  let url;
  try{url=new URL(href,location.href)}catch{return}
  if(!['http:','https:'].includes(url.protocol)||url.origin!==location.origin||!url.pathname.includes('/portfolio/'))return;
  if(!/\.pdf$/i.test(url.pathname)&&/(?:analytics|private-planner|index-builder|portfolio-header|appearance)/i.test(url.pathname))return;
  const path=decodeSafe(url.pathname).replace(/\/lecture-apps\/[a-z]+-\d+\//i,'/lecture-apps/');
  const key=url.href,entry={title:title.trim(),href:key,category,hay:normal(title+' '+category+' '+keywords+' '+path)};
  const old=searchable.get(key);
  if(old)old.hay+=' '+entry.hay;
  else searchable.set(key,entry);
 };
 function decodeSafe(s){try{return decodeURIComponent(s)}catch{return s}}
 for(const page of pages){
  if(page.id.startsWith('project-'))continue;
  const title=page.dataset.title||page.id;
  if(page.id!=='home'){
   const keywords=page.id==='research'
     ? introductions.get(page).textContent+' time series change-point detection state identification'
     : page.id==='about'?page.textContent.slice(0,1800):'';
   add(title,'#'+page.id,'Section',page.id.replaceAll('-',' ')+' '+keywords);
  }
  for(const link of page.querySelectorAll('a[href]')){
   const href=link.getAttribute('href');
   if(!href||href==='#'||href.startsWith('javascript:')||link.hasAttribute('download'))continue;
   if(page.id==='home'&&link.matches('#featured-campus')){
    add('CyberCraft',link.href,'Digital campus',link.textContent+' cyber craft networks software AI');
    continue;
   }
   // Both daily features are already indexed in their respective collections.
   if(page.id==='home'&&link.closest('.shelf-showcase,#daily'))continue;
   if(href.startsWith('#')&&pages.some(p=>p.id===href.slice(1)))continue;
   const label=(link.querySelector('strong')?.textContent||link.getAttribute('aria-label')||link.textContent||'').replace(/\s+/g,' ').trim();
   if(!label||/^download(?: pdf)?\s*[↓↗]?$|^open resource$/i.test(label))continue;
   const keywords=[...link.querySelectorAll('small,.shelf-folder,.pdf-subtitle,.pdf-credit')].map(part=>part.textContent).join(' ');
   add(label,link.href,title,keywords+' '+(link.dataset.keywords||''));
  }
 }
 const toolkit=document.querySelector('header .toolkit-tab');
 if(toolkit)add(toolkit.querySelector('img')?.alt,toolkit.href,'CyberCraft','cybercraft toolkit cybersecurity tools and references');
 for(const course of document.querySelectorAll('#teaching .course-row')){
  const code=course.querySelector('.course-code').textContent;
  const name=course.querySelector('h4').textContent;
  const term=course.closest('.term').querySelector('h3').textContent;
  add(code+' · '+name,'#teaching/'+course.id,'Teaching · '+term,course.querySelector('.course-program').textContent);
 }
 add('Affiliations and academic journey','#about/journey','Section','education biography');
 const draw=()=>{
  const query=normal(input.value),terms=query.split(/\s+/).filter(Boolean);
  clear.hidden=!query;results.replaceChildren();results.hidden=!query;status.hidden=!query;
  if(!query)return;
  const hits=[...searchable.values()].filter(x=>terms.every(t=>x.hay.includes(t))).sort((a,b)=>{
   const score=x=>normal(x.title)===query?0:normal(x.title).startsWith(query)?1:normal(x.title).includes(query)?2:3;
   return score(a)-score(b)||a.title.localeCompare(b.title,undefined,{sensitivity:'base'});
  });
  status.textContent=hits.length?hits.length+(hits.length===1?' result':' results'):'No matching pages or resources.';
  for(const hit of hits.slice(0,60)){
   const link=document.createElement('a');link.className='search-result';link.href=hit.href;
   const label=document.createElement('strong');label.textContent=hit.title;
   const category=document.createElement('small');category.textContent=hit.category;
   link.append(label,category);results.append(link);
  }
  if(hits.length>60)status.textContent+=' · Showing first 60';
 };
 input.addEventListener('input',draw);
 input.addEventListener('keydown',e=>{if(e.key==='Escape'){input.value='';draw()}if(e.key==='Enter'){const first=results.querySelector('a');if(first){e.preventDefault();location.href=first.href}}});
 clear.addEventListener('click',()=>{input.value='';draw();input.focus()});
})();
