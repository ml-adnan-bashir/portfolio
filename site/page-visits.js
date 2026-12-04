(() => {
  if (!document.querySelector('script[data-portfolio-type]')) {
    const controls = document.createElement('script');
    controls.dataset.portfolioType = '';
    controls.src = new URL('type/settings.js', document.currentScript.src);
    document.head.append(controls);
  }
})();
(() => {
  if (window.top !== window.self || location.origin !== 'https://ml-adnan-bashir.github.io' ||
      window.__portfolioAnalyticsInstalled) return;
  window.__portfolioAnalyticsInstalled = true;
  const endpoint = 'https://portfolio-visit-reports.ml-adnan-bashir.chatgpt.site/collect';
  const portfolioPath = new URL('../', document.currentScript.src).pathname;

  function canonical(url) {
    // Query strings and fragments can contain registration IDs and access codes.
    return url.origin + url.pathname.replace(/\/index\.html$/i, '/');
  }

  function record(kind, url, label) {
    if (!crypto.randomUUID) return;
    const body = new URLSearchParams({
      id: crypto.randomUUID(),
      kind,
      target: canonical(url),
      label: String(label || '').replace(/\s+/g, ' ').trim().slice(0, 150)
    });
    if (kind === 'page') {
      const date = new Intl.DateTimeFormat('sv-SE', {timeZone:'Europe/Berlin',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
      const week = Math.floor((Date.parse(date + 'T00:00:00Z') / 86400000 + 3) / 7);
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
  function showTotal(total) {
    status.classList.remove('counter-error');
    status.textContent = 'Page visits · ' + total.toLocaleString();
    const board = document.querySelector('#visit-counter .flap-board');
    if (!board) return;
    const digits = String(total).padStart(7, '0');
    while (board.children.length < digits.length) {
      const cell = document.createElement('span');
      cell.className = 'flap-digit';
      board.append(cell);
    }
    Array.from(board.children).forEach((cell, index) => {
      const digit = digits[index];
      if (cell.dataset.value === digit) return;
      const old = cell.dataset.value || '–';
      cell.dataset.value = digit;
      cell.textContent = digit;
      if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      for (const [face, value] of [['old', old], ['new', digit]]) {
        const leaf = document.createElement('span');
        leaf.className = 'flap-leaf flap-' + face;
        leaf.textContent = value;
        leaf.style.animationDelay = (index * 35 + (face === 'new' ? 190 : 0)) + 'ms';
        leaf.addEventListener('animationend', () => leaf.remove(), {once:true});
        cell.append(leaf);
      }
    });
  }

  let requestId = 0;
  async function refreshTotal() {
    if (!status) return;
    const id = ++requestId;
    try {
      const response = await fetch(new URL('/visits', endpoint), {cache:'no-store', credentials:'omit', signal:AbortSignal.timeout(10000)});
      if (!response.ok) throw new Error();
      const {total} = await response.json();
      if (!Number.isSafeInteger(total)) throw new Error();
      if (id === requestId) {
        showTotal(total);
        try { localStorage.setItem('portfolio-confirmed-visits', String(total)); } catch {}
      }
    } catch {
      if (id === requestId) { status.classList.add('counter-error'); status.textContent = 'Last confirmed count · reconnecting'; }
    }
  }
  if (status) {
    try {
      const cached = Number(localStorage.getItem('portfolio-confirmed-visits'));
      if (Number.isSafeInteger(cached) && cached >= 1814) showTotal(cached);
    } catch {}
    setInterval(() => { if (!document.hidden) refreshTotal(); }, 15000);
    document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshTotal(); });
    window.addEventListener('pageshow', event => { if (event.persisted) refreshTotal(); });
  }

  // Use the same reporting identities for old page links and Ajrak section navigation.
  const ajrak = document.documentElement.hasAttribute('data-ajrak');
  function sectionTarget() {
    const hero = document.querySelector('.intro[data-section]');
    const section = hero?.dataset.section || 'home';
    const pages = {home:'index', about:'about', research:'research', papers:'research', teaching:'teaching',
      'all-projects':'projects', 'research-apps':'research-apps', 'lecture-apps':'lecture-apps', apps:'apps'};
    const name = pages[section];
    if (name) return new URL(name + '.html', location.href);
    // Project overview and actual app opens have different reporting paths.
    return new URL('overview/' + encodeURIComponent(section) + '.html', location.href);
  }
  let previousSection = '';
  async function recordSectionNavigation() {
    const next = document.querySelector('.intro[data-section]')?.dataset.section;
    if (!next || next === previousSection) return;
    previousSection = next;
    await record('page', sectionTarget(), document.title);
    await refreshTotal();
  }
  if (ajrak) {
    previousSection = document.querySelector('.intro[data-section]')?.dataset.section || 'home';
    window.addEventListener('hashchange', recordSectionNavigation);
  }

  async function opened() {
    void refreshTotal();
    if (crypto.randomUUID && performance.getEntriesByType('navigation')[0]?.type !== 'back_forward') {
      await record('page', ajrak ? sectionTarget() : location, document.title);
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
