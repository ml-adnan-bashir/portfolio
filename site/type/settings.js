(() => {
  const root = document.documentElement;
  root.dataset.portfolioType = 'handout';
  const sheet = document.createElement('link');
  sheet.rel = 'stylesheet';
  sheet.href = new URL('type.css', document.currentScript.src);
  document.head.append(sheet);
  const cache = 'portfolio-published-font-scale';
  function apply(scale) {
    if (!Number.isInteger(scale) || scale < 80 || scale > 300) return;
    root.style.zoom = String(scale / 100);
    root.style.setProperty('--portfolio-scale', '1');
    root.dataset.publishedScale = scale;
    try { localStorage.setItem(cache, scale); } catch {}
    document.dispatchEvent(new Event('portfolio-scale-loaded'));
  }
  try { apply(Number(localStorage.getItem(cache))); } catch {}
  fetch('https://portfolio-visit-reports.ml-adnan-bashir.chatgpt.site/typography',{cache:'no-store',credentials:'omit'})
    .then(response => response.ok ? response.json() : {}).then(data => apply(data.scale)).catch(() => {});
})();