(() => {
  const root = document.documentElement;
  // Home and its embedded navigation already use the published Ajrak theme.
  if (root.hasAttribute('data-ajrak')) return;
  root.dataset.portfolioType = 'handout';
  const sheet = document.createElement('link');
  sheet.rel = 'stylesheet';
  sheet.href = new URL('type.css', document.currentScript.src);
  document.head.append(sheet);
  const home = /^\/portfolio\/site\/(index\.html)?$/.test(location.pathname);
  const api = 'https://portfolio-visit-reports.ml-adnan-bashir.chatgpt.site';
  const cache = 'portfolio-home-type';
  function apply(data) {
    if (!data || !Number.isInteger(data.scale) || data.scale < 80 || data.scale > 300) return;
    root.dataset.portfolioType = ['handout','sans','original'].includes(data.family) ? data.family : 'handout';
    root.style.setProperty('--portfolio-scale','1');
    root.style.zoom = String(data.scale / 100);
  }
  function remember(data) {
    apply(data);
    try { localStorage.setItem(cache,JSON.stringify(data)); } catch {}
  }
  try { apply(JSON.parse(localStorage.getItem(cache))); } catch {}
  const ready = fetch(api+'/typography?page=home',{cache:'no-store'})
    .then(r=>r.json()).then(remember).catch(()=>{});
  window.addEventListener('storage', event => {
    if (event.key === cache && event.newValue) {
      try { apply(JSON.parse(event.newValue)); } catch {}
    }
  });
  if (!home) return;
  let editor, tab;
  function open() {
    if(editor) return;
    tab.setAttribute('aria-expanded','true');
    editor=document.createElement('div');
    document.body.append(editor);
    const ui=editor.attachShadow({mode:'open'});
    ui.innerHTML=`<style>:host{position:fixed;right:12px;bottom:12px;z-index:2147483647}form{box-sizing:border-box;width:min(290px,88vw);padding:15px;background:#141519;color:#f4e9de;border:1px solid #63554e;border-radius:8px;font:15px/1.4 system-ui;box-shadow:0 4px 20px #0006}label{display:grid;gap:4px;margin-bottom:8px}button,select,input{font:inherit;accent-color:#d9b092}button,select,input[type=password]{background:#242529;color:inherit;border:1px solid #73665e;border-radius:4px;padding:4px 8px}[hidden],p:empty{display:none}form{background:#111215;border-color:#383a40;color:#eeeeed;color-scheme:dark}h2{font:600 16px/1.4 system-ui;margin:0 0 12px}input[type=range]{accent-color:#d2b78e}</style>
      <form aria-label="Appearance"><h2>Appearance</h2><label>Password<input type="password" autocomplete="current-password" required></label><div hidden><label>Portfolio font<select><option value="handout">Latin Modern</option><option value="sans">Screen Sans</option><option value="original">Original portfolio font</option></select></label><label>Size <output></output><input type="range" min="80" max="300" step="5"></label></div><button>Sign in</button> <button type="button" data-reset hidden>Reset</button> <button type="button" data-close>Close</button><p role="status"></p></form>`;
    const form=ui.querySelector('form'),pw=form.querySelector('[type=password]'),family=form.querySelector('select'),scale=form.querySelector('[type=range]'),button=form.querySelector('button'),status=form.querySelector('p');
    pw.focus();
    let session='',saved;
    function preview(){apply({family:family.value,scale:Number(scale.value)});form.querySelector('output').value=scale.value+'%';}
    family.oninput=scale.oninput=preview;
    const reset = form.querySelector('[data-reset]');
    reset.onclick = () => {
      if (!saved) return;
      family.value = saved.family;
      scale.value = saved.scale;
      preview();
      status.textContent = 'Restored your saved default';
    };
    form.querySelector('[data-close]').onclick=()=>{
      if(saved) apply(saved);
      if(session) fetch(api+'/report',{method:'POST',body:new URLSearchParams({action:'logout',session}),keepalive:true}).catch(()=>{});
      editor.remove();editor=null;tab.setAttribute('aria-expanded','false');tab.focus();if(location.hash==='#edit-typography')history.replaceState(null,'',location.pathname+location.search);
    };
    form.onsubmit=async e=>{
      e.preventDefault();button.disabled=true;
      try {
        const fields=session?{action:'homepage-type',session,family:family.value,scale:scale.value}:{action:'homepage-login',password:pw.value};
        const response=await fetch(api+'/report',{method:'POST',body:new URLSearchParams(fields),cache:'no-store'});
        if(!response.ok) throw Error(response.status===401?'Sign-in failed or expired. Close and reopen the editor.':'Unable to save or sign in.');
        const data=await response.json();
        if(!session){
          session=data.session;await ready;
          saved={family:root.dataset.portfolioType,scale:Math.round((Number(root.style.zoom)||1)*100)};
          family.value=saved.family;scale.value=saved.scale;preview();
          pw.value='';pw.disabled=true;pw.parentElement.hidden=true;form.querySelector('div').hidden=false;button.textContent='Set as default';reset.hidden=false;status.textContent='';
        } else {saved=data;remember(data);status.textContent='Default saved for all portfolio pages';}
      } catch(error){status.textContent=error.message;} finally{button.disabled=false;}
    };
  }
  function install() {
    const host=document.createElement('div');
    host.style.cssText='flex-basis:100%;text-align:center';
    (document.querySelector('footer') || document.body).append(host);
    const ui=host.attachShadow({mode:'open'});
    ui.innerHTML='<style>button{font:inherit;font-size:14px;color:var(--muted,#adaeb6);background:transparent;border:1px solid var(--line,#383a40);border-radius:5px;padding:6px 14px;cursor:pointer}button:hover,button:focus-visible{color:inherit;border-color:currentColor}</style><button type="button" aria-expanded="false">Appearance</button>';
    tab=ui.querySelector('button');
    tab.onclick=open;
    const headerLink=document.getElementById('appearance-link');
    if(headerLink) headerLink.onclick=e=>{e.preventDefault();open();};
    const openFromLink=()=>{if(location.hash==='#edit-typography') open();};
    window.addEventListener('hashchange',openFromLink);
    openFromLink();
  }
  if(document.body) install(); else document.addEventListener('DOMContentLoaded',install,{once:true});
})();
