/* Analytic 3D sphere rendering for the portfolio's rotating app logos.
   A ray/sphere intersection gives every visible pixel a surface normal and
   stable studio lighting. Logos are applied to the spherical surface, not
   transformed as flat images. No WebGL or external dependencies required. */
(() => {
  'use strict';
  const ownURL = document.currentScript?.src || location.href;
  const N = 128, R = 60, C = N / 2, T = 128, ROTATION_MS = 7000;
  const catalog = {
  "lecture-apps/cs-344/activity1.html": {
    "sheet": "apps",
    "col": 0,
    "row": 0,
    "color": 0
  },
  "apps/wg-edu/index.html": {
    "sheet": "apps",
    "col": 1,
    "row": 0,
    "color": 1
  },
  "research-apps/segstream/index.html": {
    "sheet": "apps",
    "col": 2,
    "row": 0,
    "color": 2
  },
  "apps/non-necessarily/crossword.html": {
    "sheet": "puzzles",
    "col": 0,
    "row": 0,
    "color": 2
  },
  "apps/non-necessarily/cloud.html": {
    "sheet": "puzzles",
    "col": 1,
    "row": 0,
    "color": 0
  },
  "lecture-apps/cy-752/activity1.html": {
    "sheet": "apps",
    "col": 5,
    "row": 0,
    "color": 2
  },
  "lecture-apps/cy-752/CY752_Week14_Visual_Lab.html": {
    "sheet": "apps",
    "col": 0,
    "row": 1,
    "color": 0
  },
  "lecture-apps/cy-752/activity2.html": {
    "sheet": "apps",
    "col": 1,
    "row": 1,
    "color": 1
  },
  "lecture-apps/cy-752/Quiz-Three.html": {
    "sheet": "apps",
    "col": 2,
    "row": 1,
    "color": 2
  },
  "apps/raftar/index.html": {
    "sheet": "apps",
    "col": 3,
    "row": 1,
    "color": 0
  },
  "lecture-apps/cs-260/CS260_Routing_Lab.html": {
    "sheet": "apps",
    "col": 4,
    "row": 1,
    "color": 1
  },
  "apps/blackbone/index.html": {
    "sheet": "apps",
    "col": 5,
    "row": 1,
    "color": 2
  },
  "apps/NCSA/ncsa_4.html": {
    "sheet": "apps",
    "col": 0,
    "row": 2,
    "color": 0
  },
  "apps/bashir-benchmark/index.html": {
    "sheet": "apps",
    "col": 1,
    "row": 2,
    "color": 1
  },
  "apps/net-simulator/index.html": {
    "sheet": "apps",
    "col": 2,
    "row": 2,
    "color": 2
  },
  "lecture-apps/cs-260/CS260_Network_Plane_Explorer_Visualizer.html": {
    "sheet": "apps",
    "col": 3,
    "row": 2,
    "color": 0
  },
  "lecture-apps/cs-260/CS260_Practice.html": {
    "sheet": "apps",
    "col": 4,
    "row": 2,
    "color": 1
  },
  "lecture-apps/cs-344/CS344_Week14.html": {
    "sheet": "apps",
    "col": 5,
    "row": 2,
    "color": 2
  },
  "lecture-apps/cs-344/CS344_Neural_Networks_Tutorial.html": {
    "sheet": "apps",
    "col": 0,
    "row": 3,
    "color": 0
  },
  "research-apps/olinear.html": {
    "sheet": "apps",
    "col": 1,
    "row": 3,
    "color": 1
  },
  "lecture-apps/cs-260/activity1.html": {
    "sheet": "apps",
    "col": 2,
    "row": 3,
    "color": 2
  },
  "lecture-apps/cs-260/activity2.html": {
    "sheet": "apps",
    "col": 3,
    "row": 3,
    "color": 0
  },
  "lecture-apps/cs-260/CS260_Week_14.html": {
    "sheet": "apps",
    "col": 4,
    "row": 3,
    "color": 1
  },
  "lecture-apps/cs-344/CS344_Robot_Lab.html": {
    "sheet": "apps",
    "col": 5,
    "row": 3,
    "color": 2
  },
  "lecture-apps/cs-344/CS344_Quiz.html": {
    "sheet": "apps",
    "col": 0,
    "row": 4,
    "color": 0
  },
  "apps/zarb/index.html": {
    "sheet": "apps",
    "col": 2,
    "row": 4,
    "color": 2
  },
  "lecture-apps/cs-344/CS344_Last_Shuttle.html": {
    "sheet": "apps",
    "col": 3,
    "row": 4,
    "color": 0
  },
  "apps/urdu-cloud/index.html": {
    "sheet": "apps",
    "col": 4,
    "row": 4,
    "color": 1
  },
  "#lecture-apps": {
    "sheet": "collections",
    "col": 0,
    "row": 0,
    "color": 0
  },
  "#misc-apps": {
    "sheet": "collections",
    "col": 1,
    "row": 0,
    "color": 1
  },
  "#research-apps": {
    "sheet": "collections",
    "col": 2,
    "row": 0,
    "color": 2
  }
};
  const sheetSpecs = {apps:['app-icons-3d.png',6,5], puzzles:['word-puzzle-icons.png',2,1], collections:['collection-icons-3d.png',3,1]};
  const colors = [[32,83,78],[113,42,58],[51,65,72]];
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const scope = ':is(#apps,#all-projects,#research-apps,#lecture-apps,#misc-apps,#home) .grid .tile';
  const records = new Map(), visible = new Set(), textures = new Map();
  let last = -Infinity, frame = 0;
  const samples = [];
  const clamp = (n,a,b) => Math.min(b,Math.max(a,n));
  // The sphere's depth and lighting do not rotate with the decal. This keeps
  // the 3D silhouette solid and ensures reflections stay on the light-facing side.
  for(let iy=0;iy<N;iy++) for(let ix=0;ix<N;ix++){
    const x=(ix+.5-C)/R, y=(C-iy-.5)/R, r2=x*x+y*y, r=Math.sqrt(r2);
    const alpha=clamp((1-r)*R+.5,0,1);
    if(!alpha) continue;
    const z=Math.sqrt(Math.max(0,1-r2));
    const ndl=Math.max(0,-.42*x+.58*y+.70*z);
    const highlight=Math.pow(Math.max(0,-.24*x+.33*y+.913*z),42)*.75;
    const sheen=Math.pow(Math.max(0,.60*x-.50*y+.625*z),32)*.13;
    const rim=Math.pow(1-z,3)*.12;
    samples.push({i:(iy*N+ix)*4,x,y,z,alpha,shade:.52+.64*ndl,highlight:highlight+sheen+rim});
  }
  const loadSheet = ([url,columns,rows]) => new Promise((resolve,reject)=>{
    const im=new Image(); im.onload=()=>resolve({im,columns,rows}); im.onerror=reject;
    im.src=new URL(url,ownURL).href;
  });
  const sheets=Object.fromEntries(Object.entries(sheetSpecs).map(([id,spec])=>[id,loadSheet(spec).catch(()=>null)]));
  async function textureFor(key){
    if(textures.has(key)) return textures.get(key);
    const def=catalog[key];
    const promise=(async()=>{
      const sheet=await sheets[def.sheet]; if(!sheet) return null;
      const c=document.createElement('canvas');c.width=c.height=T;
      const ctx=c.getContext('2d',{willReadFrequently:true}); if(!ctx) return null;
      const w=sheet.im.naturalWidth/sheet.columns,h=sheet.im.naturalHeight/sheet.rows;
      ctx.drawImage(sheet.im,def.col*w,def.row*h,w,h,0,0,T,T);
      return ctx.getImageData(0,0,T,T).data;
    })().catch(()=>null);
    textures.set(key,promise);return promise;
  }
  function draw(rec,theta){
    const out=rec.buffer.data, tex=rec.texture, base=colors[rec.def.color];
    const co=Math.cos(theta), si=Math.sin(theta);
    for(const p of samples){
      // Transform the intersection normal into the rotating object's frame.
      // Opposite hemispheres have the same logo, both the correct way round.
      const qx=p.x*co-p.z*si, qz=p.x*si+p.z*co;
      const lx=qx*(qz>=0?1:-1), ly=p.y, face=Math.abs(qz);
      const d=Math.sqrt(lx*lx+ly*ly);
      const badge=clamp((.89-d)*R*.8,0,1)*clamp((face-.40)*R,0,1);
      const border=clamp((.925-d)*R*.8,0,1)*clamp((face-.36)*R,0,1);
      let rr=base[0]*(1-border)+166*border, gg=base[1]*(1-border)+147*border, bb=base[2]*(1-border)+105*border;
      rr=rr*(1-badge)+244*badge;gg=gg*(1-badge)+240*badge;bb=bb*(1-badge)+226*badge;
      // The printed emblem is projected onto the curved ivory surface.
      if(badge>0 && Math.abs(lx)<.80 && Math.abs(ly)<.80){
        const u=clamp(Math.floor((lx/.80+1)*.5*T),0,T-1);
        const v=clamp(Math.floor((1-ly/.80)*.5*T),0,T-1);
        const j=(v*T+u)*4, a=tex[j+3]/255*badge;
        rr=rr*(1-a)+tex[j]*a;gg=gg*(1-a)+tex[j+1]*a;bb=bb*(1-a)+tex[j+2]*a;
      }
      const shine=p.highlight*255;
      out[p.i]=clamp(rr*p.shade+shine,0,255);
      out[p.i+1]=clamp(gg*p.shade+shine,0,255);
      out[p.i+2]=clamp(bb*p.shade+shine,0,255);
      out[p.i+3]=Math.round(p.alpha*255);
    }
    rec.ctx.putImageData(rec.buffer,0,0);
  }
  const observer='IntersectionObserver' in window?new IntersectionObserver(items=>{
    for(const i of items){const rec=records.get(i.target);if(!rec)continue;
      if(i.isIntersecting)visible.add(rec);else visible.delete(rec);
    }
    if(visible.size && !frame) frame=requestAnimationFrame(tick);
  },{rootMargin:'80px'}):null;
  function tick(now){
    frame=0;
    if(now-last>=42){
      last=now;
      for(const rec of visible)draw(rec, reduced.matches?0:now/ROTATION_MS*Math.PI*2+rec.phase);
    }
    if(visible.size&&!reduced.matches) frame=requestAnimationFrame(tick);
  }
  function remove(tile){
    const rec=records.get(tile);if(!rec)return;
    observer?.unobserve(tile);visible.delete(rec);rec.canvas.remove();
    tile.classList.remove('has-live-orb');records.delete(tile);
  }
  async function setup(tile){
    const key=tile.getAttribute('href'), old=records.get(tile);
    if(old?.key===key)return;
    if(old)remove(tile);
    if(!Object.hasOwn(catalog,key))return;
    const canvas=document.createElement('canvas');canvas.width=canvas.height=N;canvas.className='app-orb';
    canvas.setAttribute('aria-hidden','true');
    const ctx=canvas.getContext('2d');if(!ctx)return;
    const rec={key,def:catalog[key],canvas,ctx,buffer:ctx.createImageData(N,N),phase:0,texture:null};
    records.set(tile,rec);
    const texture=await textureFor(key);
    if(!texture||records.get(tile)!==rec){if(records.get(tile)===rec)remove(tile);return;}
    rec.texture=texture;
    rec.phase=(Object.keys(catalog).indexOf(key)%7)*.17;
    draw(rec,0);
    tile.insertBefore(canvas,tile.firstChild);tile.classList.add('has-live-orb');
    if(observer)observer.observe(tile);
    else{visible.add(rec);if(!frame)frame=requestAnimationFrame(tick)}
  }
  function start(){
    document.querySelectorAll(scope).forEach(setup);
    // The daily featured card changes its URL without a full page reload.
    const home=document.getElementById('home');
    if(home)new MutationObserver(changes=>{for(const change of changes)if(change.target.matches?.('.tile'))setup(change.target)})
      .observe(home,{subtree:true,attributes:true,attributeFilter:['href']});
    reduced.addEventListener('change',()=>{
      if(reduced.matches){if(frame)cancelAnimationFrame(frame);frame=0;for(const rec of visible)draw(rec,0)}
      else if(!frame&&visible.size)frame=requestAnimationFrame(tick);
    });
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
})();