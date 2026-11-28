(() => {
  if (window.top !== window.self || location.origin !== 'https://ml-adnan-bashir.github.io' ||
      window.__portfolioAnalyticsInstalled || !crypto.randomUUID) return;
  window.__portfolioAnalyticsInstalled = true;
  const endpoint = 'https://portfolio-visit-reports.ml-adnan-bashir.chatgpt.site/collect';
  const portfolioPath = new URL('../', document.currentScript.src).pathname;

  function canonical(url) {
    // Query strings and fragments can contain registration IDs and access codes.
    return url.origin + url.pathname.replace(/\/index\.html$/i, '/');
  }

  function record(kind, url, label) {
    const body = new URLSearchParams({
      id: crypto.randomUUID(),
      kind,
      target: canonical(url),
      label: String(label || '').replace(/\s+/g, ' ').trim().slice(0, 150)
    });
    if (kind === 'page') {
      // Rotate the anonymous browser ID each Monday at midnight in Pakistan.
      const week = Math.floor((Date.now() + 5*3600000 + 3*86400000) / (7*86400000));
      try {
        const key = 'portfolio-weekly-viewer';
        const saved = localStorage.getItem(key) || '';
        let [period, viewer] = saved.split(':');
        if (period !== String(week) || !viewer) {
          viewer = crypto.randomUUID();
          localStorage.setItem(key, week + ':' + viewer);
        }
        body.set('viewer', viewer);
      } catch { /* Visits still count when browser storage is unavailable. */ }
    }
    const send = () => fetch(endpoint, {
      method: 'POST', body, keepalive: true, credentials: 'omit', referrerPolicy: 'no-referrer'
    });
    // The id is reused if delivery is uncertain so the collector can deduplicate.
    return send().then(response => response.status >= 500 ? send() : response)
      .catch(() => send()).catch(() => {});
  }

  const status = document.querySelector('#visit-counter .visit-counter-status');
  let requestId = 0;
  async function refreshTotal() {
    if (!status) return;
    const id = ++requestId;
    try {
      const response = await fetch(new URL('/visits', endpoint), {cache:'no-store', credentials:'omit'});
      if (!response.ok) throw new Error();
      const {total,weekly} = await response.json();
      if (!Number.isSafeInteger(total)) throw new Error();
      if (id === requestId) status.textContent = 'Page visits · ' + total.toLocaleString() + (Number.isSafeInteger(weekly) ? ' · Unique viewers this week · ' + weekly.toLocaleString() : '');
    } catch {
      if (id === requestId) status.textContent = 'Page visits unavailable';
    }
  }
  if (status) {
    status.textContent = 'Page visits · …';
    document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshTotal(); });
    window.addEventListener('pageshow', event => { if (event.persisted) refreshTotal(); });
  }

  async function opened() {
    if (performance.getEntriesByType('navigation')[0]?.type !== 'back_forward') {
      await record('page', location, document.title);
    }
    await refreshTotal();
  }

  function activated(event) {
    if (!event.isTrusted || (event.type === 'auxclick' ? event.button !== 1 : event.button !== 0)) return;
    const link = event.target.closest?.('a[href],area[href]');
    if (!link) return;
    const target = new URL(link.href, location.href);
    if (!/^https?:$/.test(target.protocol)) return;
    const internal = target.origin === location.origin && target.pathname.startsWith(portfolioPath);
    // The destination records its own view for ordinary internal navigation.
    if (internal && !link.hasAttribute('download') && /(?:\/|\.html?)$/i.test(target.pathname)) return;
    if (target.hash && canonical(target) === canonical(location)) return;
    record('link', target, link.getAttribute('aria-label') || link.textContent || link.title);
  }

  if (document.prerendering) document.addEventListener('prerenderingchange', opened, { once: true });
  else opened();
  document.addEventListener('click', activated, true);
  document.addEventListener('auxclick', activated, true);
})();
