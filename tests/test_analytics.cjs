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
async function instance(href,section,options={}) {
  const {store=new Map(), now=Date.UTC(2026,11,18,12), referrer='', width=1280, navigation='navigate'}=options;
  const calls=[],events={},docEvents={};
  class Clock extends Date {static now() { return now; }}
  const status={textContent:'Page visits · …',classList:{add(){},remove(){}}};
  const location=new URL(href);
  const win={
    addEventListener:(name,cb)=>{events[name]=cb;},
    innerWidth:width, navigator:options.navigator,
    performance:{getEntriesByType:()=>[{type:navigation}]}
  };
  win.top=win.self=win;
  let total=4000, retry=options.retry;
  const document={
    currentScript:{src:'https://ml-adnan-bashir.github.io/portfolio/site/page-visits.js'},
    title:'Portfolio',hidden:false,prerendering:false,baseURI:href,referrer,
    documentElement:{hasAttribute:name=>Boolean(section)&&name==='data-ajrak'},
    querySelector:q=>q==='#visit-counter .visit-counter-status'&&section?status:q==='.intro[data-section]'&&section?{dataset:{section}}:null,
    addEventListener:(name,cb)=>{docEvents[name]=cb;}
  };
  vm.runInNewContext(counting,{window:win,document,location,URL,URLSearchParams,crypto:{randomUUID},AbortSignal,Intl,Date:Clock,Number,console,
    localStorage:options.storage || {getItem:key=>store.get(key)??null,setItem:(key,val)=>store.set(key,val)},setInterval(){},matchMedia:()=>({matches:true}),
    fetch:async(url,options)=>{
      if(options.method==='POST'){
        const fields=Object.fromEntries(options.body);
        calls.push(fields);
        if(retry){retry=false;return {ok:false,status:503};}
        if(calls.filter(c=>c.id===fields.id).length===1||options.retry&&calls.length===2)total++;
        return {ok:true,status:200};
      }
      return {ok:true,json:async()=>({total})};
    }});
  await tick();await tick();
  function click(href,init={}) {
    const link={
      getAttribute:name=>name==='href'?href:null,
      hasAttribute:name=>name==='download'&&init.download, textContent:'Test'
    };
    docEvents.click({isTrusted:true, type:'click',button:0, target:{closest:()=>link}, ...init});
  }
  return {calls,events,docEvents,status,location,document,store,click};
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
  const retry=await instance('https://ml-adnan-bashir.github.io/portfolio/site/apps/demo.html',null,{retry:true});
  assert.equal(retry.calls.length,2);assert.deepEqual(retry.calls[0],retry.calls[1]);

  const page='https://ml-adnan-bashir.github.io/portfolio/site/apps/demo.html';
  const visit=async options=>(await instance(page,null,options)).calls[0];
  const store=new Map(), now=Date.UTC(2026,11,18,12), day=86400000;
  const first=await visit({store,now});
  assert.match(first.browser,/^[a-f0-9-]{36}$/);
  assert.match(first.viewer,/^[a-f0-9-]{36}$/);
  assert.notEqual(first.viewer,first.browser);
  const second=await visit({store,now:now+day});
  assert.equal(first.browser,second.browser);
  assert.equal(first.viewer,second.viewer);
  assert.notEqual(first.id,second.id);
  const weekLater=await visit({store,now:now+7*day});
  assert.equal(weekLater.browser,first.browser);
  assert.notEqual(weekLater.viewer,first.viewer);
  assert.equal((await visit({store,now:now+180*day-1})).browser,first.browser);
  assert.notEqual((await visit({store,now:now+180*day})).browser,first.browser);
  assert.notEqual((await visit({now})).browser,first.browser);
  for(const options of [
    {navigator:{globalPrivacyControl:true}}, {navigator:{doNotTrack:'1'}},
    {storage:{getItem(){throw new Error('blocked');}}},
    {storage:{getItem:()=>null,setItem(){throw new Error('full');}}},
    {storage:{getItem:()=>null,setItem(){}}}
  ]) {
    const anonymous=await visit({store,...options});
    assert.equal(anonymous.kind,'page');
    assert(!('viewer' in anonymous || 'browser' in anonymous));
  }
  for(const [width,group] of [[0,'unknown'],[639,'compact'],[640,'medium'],[1023,'medium'],[1024,'wide']]) {
    assert.equal((await visit({width})).screen,group);
  }
  for(const [referrer,source] of [
    ['','direct'],[home.location.href,'internal'],['invalid','unknown'],
    ['https://www.google.com.pk/search?q=private','search'],['https://www.linkedin.com/profile#private','social'],
    ['https://notfacebook.com/secret','external'],['https://www.google.com.example.org/hidden','external']
  ]) {
    const view=await visit({referrer});
    assert.equal(view.source,source);
    assert.equal(Object.hasOwn(view,'referrer'),false);
    assert.doesNotMatch(JSON.stringify(view),/private|secret|google|linkedin|facebook/i);
  }
  const referrer='https://duckduckgo.com/?q=private';
  for (const navigation of ['reload','back_forward']) {
    assert.equal((await visit({referrer,navigation})).source,'internal');
  }
  const app=await instance(page+'#first',null,{referrer});
  app.click('#first');
  app.click('#next');
  app.location.hash='#next';
  await app.events.hashchange();
  app.click('#next',{defaultPrevented:true});
  app.click('#next',{ctrlKey:true});
  app.click('some-other-app.html');
  app.events.pageshow({persisted:true});
  assert.deepEqual(app.calls.map(c=>c.source),['search','internal','internal','internal']);
  assert.equal(new Set(app.calls.map(c=>c.browser)).size,1);
  app.click('https://example.org/handout.pdf?private=1#private');
  const house=await instance('https://ml-adnan-bashir.github.io/portfolio/site/on-the-house/index.html',null);
  assert.equal(house.calls.length,1);
  house.click('apps/image-room/');
  assert.equal(house.calls.length,1);
  const tool=await instance('https://ml-adnan-bashir.github.io/portfolio/site/on-the-house/apps/image-room/?q=private',null);
  assert.equal(tool.calls.length,1);
  assert.equal(tool.calls[0].target,'https://ml-adnan-bashir.github.io/portfolio/site/on-the-house/apps/image-room/');
  tool.click('/portfolio/site/handouts/guide.pdf');
  assert.equal(tool.calls[1].kind,'link');
  const outbound=app.calls.at(-1);
  assert.equal(outbound.kind,'link');
  assert.equal(outbound.target,'https://example.org/handout.pdf');
  for(const key of ['viewer','browser','screen','source']) assert(!(key in outbound));
  console.log('Analytics checks passed for navigation, retries, URL privacy, browser expiry, privacy preferences, screen and source groups, and dashboard syntax.');
})().catch(error=>{console.error(error);process.exitCode=1;});
