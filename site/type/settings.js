(() => {
  function install() {
    if (window.self !== window.top || document.querySelector('portfolio-type-settings')) return;
    const host = document.createElement('portfolio-type-settings');
    const ui = host.attachShadow({mode:'open'});
    ui.innerHTML = `<style>:host{display:block;position:relative;z-index:5;text-align:center;margin:12px auto;color:#262727;font:14px/1.5 system-ui}button,select,input{font:inherit}button{cursor:pointer}dialog{color:#262727;background:#faf8f1;border:1px solid #777;border-radius:8px;padding:20px;box-sizing:border-box;width:min(24rem,90%);max-height:85%;overflow:auto;text-align:left}label{display:grid;gap:5px;margin:12px 0}summary{cursor:pointer}dialog::backdrop{background:#0006}@media print{:host{display:none}}.zoom-bar{display:inline-flex;align-items:center;gap:10px;max-width:100%;padding:6px 12px;border:1px solid #777;border-radius:8px;background:#faf8f1;color:#222}.zoom-bar label{display:flex;align-items:center;gap:8px;margin:0}.zoom-bar input{width:clamp(55px,28vw,180px);cursor:pointer}.zoom-bar output{min-width:4ch;font-variant-numeric:tabular-nums}</style>
      <div class="zoom-bar"><label>Zoom <input type="range" min="80" max="300" step="5"><output></output></label><button type="button" aria-label="Typography settings" title="Typography settings">Aa</button></div><dialog><form method="dialog"><strong>Portfolio typography</strong>
      <label>Template<select><option value="handout">PCC Workshop Handout</option><option value="sans">Screen Sans</option><option value="original">Original page design</option></select></label>
      <details><summary>Handout font reference</summary>Latin Modern Sans Bold · cover 29.89 pt, page titles 22.91 pt, sections 14.35 pt. Sans Regular · subtitle 17.93 pt, running header 10.91 pt. Roman · body 11.96 pt, URL and italic footer 10.91 pt. Mono · code 11.96 pt.</details>
      <button>Done</button></form></dialog>`;
    document.body.append(host);
    const dialog = ui.querySelector('dialog'), template = ui.querySelector('select'), scale = ui.querySelector('input');
    ui.querySelector('button').onclick = () => dialog.showModal();
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem('portfolio-typography-v1')) || {}; } catch {}
    template.value = ['original','sans','handout'].includes(saved.template) ? saved.template : 'handout';
    scale.value = saved.scale || 100;
    function apply() {
      document.documentElement.dataset.portfolioType = template.value;
      document.documentElement.style.setProperty('--portfolio-scale', '1');
      document.documentElement.style.zoom = String(Number(scale.value) / 100);
      ui.querySelector('output').value = scale.value + '%';
    }
    ui.addEventListener('input', () => {
      apply();
      try { localStorage.setItem('portfolio-typography-v1',JSON.stringify({template:template.value,scale:scale.value})); } catch {}
    });
    apply();
  }
  const sheet = document.createElement('link');
  sheet.rel='stylesheet'; sheet.href=new URL('type.css',document.currentScript.src); document.head.append(sheet);
  if (document.readyState==='loading') document.addEventListener('DOMContentLoaded',install,{once:true}); else install();
})();
