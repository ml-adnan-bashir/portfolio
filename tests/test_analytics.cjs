// Exercise the real shared tracker with an isolated DOM and mocked collector.
// No requests are sent to production and no visit totals are modified.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const {randomUUID} = require('node:crypto');
const source = fs.readFileSync(path.join(__dirname,'../site/page-visits.js'),'utf8');
const dashboard = fs.readFileSync(path.join(__dirname,'../site/analytics.html'),'utf8');
for(const m of dashboard.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)) new vm.Script(m[1]);
const start=source.indexOf('(() => {\n  if (window.top !== window.self');
const end=source.indexOf('\n(() => {\n  const logos',start);
assert(start>=0 && end>start);
const counting=source.slice(start,end);
const tick=()=>new Promise(resolve=>setImmediate(resolve));
async function instance(href,section,shouldRetry=false) {
  const calls=[],events={},docEvents={},store=new Map();
  const status={textContent:'Page visits · …',classList:{add(){},remove(){}}};
  const location=new URL(href);
  const win={addEventListener:(name,cb)=>{events[name]=cb;}};
  win.top=win.self=win;
  let total=4000, retry=shouldRetry;
  const document={
    currentScript:{src:'https://ml-adnan-bashir.github.io/portfolio/site/page-visits.js'},
    title:'Portfolio',hidden:false,prerendering:false,baseURI:href,
    documentElement:{hasAttribute:name=>Boolean(section)&&name==='data-ajrak'},
    querySelector:q=>q==='#visit-counter .visit-counter-status'&&section?status:q==='.intro[data-section]'&&section?{dataset:{section}}:null,
    addEventListener:(name,cb)=>{docEvents[name]=cb;}
  };
  vm.runInNewContext(counting,{window:win,document,location,URL,URLSearchParams,crypto:{randomUUID},AbortSignal,Intl,Date,Number,console,
    localStorage:{getItem:key=>store.get(key)??null,setItem:(key,val)=>store.set(key,val)},setInterval(){},matchMedia:()=>({matches:true}),
    fetch:async(url,options)=>{
      if(options.method==='POST'){
        const fields=Object.fromEntries(options.body);
        calls.push(fields);
        if(retry){retry=false;return {ok:false,status:503};}
        if(calls.filter(c=>c.id===fields.id).length===1||shouldRetry&&calls.length===2)total++;
        return {ok:true,status:200};
      }
      return {ok:true,json:async()=>({total})};
    }});
  await tick();await tick();
  return {calls,events,docEvents,status,location,document,store};
}
(async()=>{
  const home=await instance('https://ml-adnan-bashir.github.io/portfolio/site/index.html','home');
  assert.equal(home.calls.length,1);
  assert.equal(home.calls[0].target,'https://ml-adnan-bashir.github.io/portfolio/site/');
  assert.equal(home.status.textContent,'Page visits · '+(4001).toLocaleString());
  await home.events.hashchange();await tick();
  assert.equal(home.calls.length,2);assert.notEqual(home.calls[0].id,home.calls[1].id);
  home.events.pageshow({persisted:true});await tick();
  assert.equal(home.calls.length,3);
  const reload=await instance(home.location.href,'home');
  assert.equal(reload.calls.length,1);assert.notEqual(reload.calls[0].id,home.calls[0].id);
  const almari=await instance('https://ml-adnan-bashir.github.io/portfolio/Almari/new%20tool.html?private=1#fragment');
  assert.equal(almari.calls[0].target,'https://ml-adnan-bashir.github.io/portfolio/Almari/new%20tool.html');
  const collection=await instance('https://ml-adnan-bashir.github.io/portfolio/site/index.html#almari','almari');
  assert.equal(collection.calls[0].target,'https://ml-adnan-bashir.github.io/portfolio/site/almari.html');
  const retry=await instance('https://ml-adnan-bashir.github.io/portfolio/site/apps/demo.html',null,true);
  assert.equal(retry.calls.length,2);assert.equal(retry.calls[0].id,retry.calls[1].id);
  console.log('Analytics tests passed: load, reload, navigation, history restore, new Almari page, URL privacy, retry identity, dashboard script syntax.');
})().catch(error=>{console.error(error);process.exitCode=1;});
