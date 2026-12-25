(() => {
  // Standalone sites opt out of presentation changes, while retaining analytics.
  if (document.currentScript?.hasAttribute('data-standalone') || location.pathname.endsWith('/apps/NCSA/ncsa_4.html')) return;
  const site = new URL('.', document.currentScript.src);
  const brand = document.querySelector('header.wrap > a.brand[href="#home"]');
  if (!brand && window.top === window.self && !document.getElementById('portfolio-header-frame')) {
    const sheet = document.createElement('link');
    sheet.rel = 'stylesheet';
    sheet.href = new URL('ajrak/home-band.css?v=shared-chrome2', site);
    document.head.append(sheet);
    const frame = document.createElement('iframe');
    frame.id = 'portfolio-header-frame';
    frame.title = 'Portfolio navigation';
    const group = location.pathname.match(/\/(research-apps|lecture-apps|apps|Almari)\//);
    const course = /\/lecture-apps\/cybercraft\/(?:index\.html)?$/.test(location.pathname);
    const section = course ? 'cybercraft' : group?.[1]==='Almari'?'apps':group?.[1]||'home';
    frame.src = new URL('portfolio-header.html?v=shared-chrome2#' + section, site);
    document.documentElement.dataset.portfolioBand = '';
    document.getElementById('portfolio-home-band')?.remove();
    document.body.prepend(frame);
  }
  const relativePath = location.pathname.slice(site.pathname.length);
  const inCollection = location.pathname.startsWith(site.pathname) &&
    /^(?:apps|lecture-apps|research-apps|projects)\//.test(relativePath);
  const rootLecture = location.pathname.startsWith(new URL('../', site).pathname) &&
    /^[a-z]{2,5}[ _-]?\d{3}[ _.\-].*\.html?$/i.test(location.pathname.split('/').pop());
  const inAlmari = location.pathname.startsWith(new URL('../Almari/', site).pathname);
  if ((inCollection || rootLecture || inAlmari) && !document.querySelector('[data-ajrak-app-theme]')) {
    const theme = document.createElement('link');
    theme.rel = 'stylesheet';
    theme.href = new URL('ajrak/apps.css', site);
    theme.dataset.ajrakAppTheme = '';
    const root = document.documentElement;
    function matchSurface() {
      for (const surface of [document.body, root]) {
        const rgba = getComputedStyle(surface).backgroundColor.match(/[\d.]+/g);
        if (rgba && (rgba.length === 3 || Number(rgba[3]) > 0.5)) {
          const [r, g, b] = rgba.map(Number);
          root.dataset.ajrakApp = 0.21*r + 0.72*g + 0.07*b < 125 ? 'dark' : 'light';
          return;
        }
      }
      const color = getComputedStyle(document.body).color.match(/[\d.]+/g);
      root.dataset.ajrakApp = color && Number(color[1]) > 165 ? 'dark' : 'light';
    }
    matchSurface();
    document.head.append(theme);
  }
  if (!document.documentElement.hasAttribute('data-ajrak') && !document.querySelector('script[data-portfolio-type]')) {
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

  // Only coarse categories leave the page. A reload or a restored page can
  // carry the original external referrer even though it is an internal visit.
  function entrySource() {
    const type = window.performance?.getEntriesByType?.('navigation')?.[0]?.type;
    if (type === 'reload' || type === 'back_forward') return 'internal';
    if (document.referrer === '') return 'direct';
    try {
      const ref = new URL(document.referrer);
      if (ref.origin === location.origin) return 'internal';
      if (!/^https?:$/.test(ref.protocol)) return 'unknown';
      const host = ref.hostname;
      if (/(^|\.)(google\.(?:com|[a-z]{2}|(?:com|co)\.[a-z]{2})|bing\.com|duckduckgo\.com|search\.yahoo\.com|ecosia\.org|search\.brave\.com|baidu\.com|yandex\.(?:com|ru))$/.test(host)) return 'search';
      if (/(^|\.)(linkedin\.com|lnkd\.in|facebook\.com|instagram\.com|x\.com|twitter\.com|t\.co|reddit\.com|youtube\.com|youtu\.be|tiktok\.com|whatsapp\.com|t\.me)$/.test(host)) return 'social';
      return 'external';
    } catch { return 'unknown'; }
  }

  // Preserve the existing weekly series. The second random ID has a fixed
  // lifetime so returning to the portfolio never extends its expiry.
  const browserLifetime = 180 * 86400000;
  const uuid = /^[a-f\d]{8}-(?:[a-f\d]{4}-){3}[a-f\d]{12}$/i;
  function storedId(key, valid, period) {
    const [saved, id] = (localStorage.getItem(key) || '').split(':');
    if (uuid.test(id) && valid(Number(saved))) return id;
    const next = crypto.randomUUID();
    const value = period + ':' + next;
    localStorage.setItem(key, value);
    if (localStorage.getItem(key) === value) return next;
  }

  function addViewerIds(body) {
    const nav = window.navigator;
    if (nav?.globalPrivacyControl || [nav?.doNotTrack, nav?.msDoNotTrack, window.doNotTrack]
        .some(value => value === '1' || value === 1 || value === 'yes')) return;
    try {
      const now = Date.now();
      const date = new Intl.DateTimeFormat('sv-SE', {timeZone:'Europe/Berlin',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(now));
      const week = Math.floor((Date.parse(date + 'T00:00:00Z') / 86400000 + 3) / 7);
      const viewer = storedId('portfolio-weekly-viewer', saved => saved === week, week);
      const browser = storedId('portfolio-browser-v1', expires => expires > now && expires <= now + browserLifetime, now + browserLifetime);
      if (viewer && browser) {
        body.set('viewer', viewer);
        body.set('browser', browser);
      }
    } catch { /* The view still counts when browser storage is blocked. */ }
  }

  function record(kind, url, label, source) {
    if (!crypto.randomUUID) return;
    const body = new URLSearchParams({
      id: crypto.randomUUID(),
      kind,
      target: canonical(url),
      label: String(label || '').replace(/\s+/g, ' ').trim().slice(0, 150)
    });
    if (kind === 'page') {
      const w = window.innerWidth;
      body.set('screen', !Number.isFinite(w) || w <= 0 ? 'unknown' : w < 640 ? 'compact' : w < 1024 ? 'medium' : 'wide');
      body.set('source', source);
      addViewerIds(body);
    }
    const send = () => fetch(endpoint, {
      method: 'POST', body, keepalive: true, credentials: 'omit', referrerPolicy: 'no-referrer',
      ...(typeof AbortSignal.timeout === 'function' ? {signal: AbortSignal.timeout(8000)} : {})
    });
    // The id is reused if delivery is uncertain so the collector can deduplicate.
    return (async () => {
      for (let attempt = 0; attempt < 2; attempt++) {
        try {
          const response = await send();
          if (response.ok) return true;
          if (response.status < 500 && response.status !== 429) break;
        } catch { /* Retry once with the same event ID. */ }
      }
      console.warn('Portfolio visit could not be confirmed.');
      return false;
    })();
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
      const response = await fetch(new URL('/visits', endpoint), {cache:'no-store', credentials:'omit', ...(typeof AbortSignal.timeout === 'function' ? {signal:AbortSignal.timeout(10000)} : {})});
      if (!response.ok) throw new Error();
      const {total} = await response.json();
      if (!Number.isSafeInteger(total) || total < 0) throw new Error('Invalid visit count');
      if (id === requestId) {
        showTotal(total);
        try { localStorage.setItem('portfolio-confirmed-visits', String(total)); } catch {}
      }
    } catch {
      if (id === requestId) {
        status.classList.add('counter-error');
        const confirmed = status.textContent.match(/[\d,.\s]+$/)?.[0]?.trim();
        status.textContent = confirmed && /\d/.test(confirmed) ? 'Last confirmed visits · ' + confirmed + ' · reconnecting' : 'Page visits · reconnecting';
      }
    }
  }
  if (status) {
    try {
      const saved = localStorage.getItem('portfolio-confirmed-visits');
      const cached = Number(saved);
      if (saved !== null && Number.isSafeInteger(cached) && cached >= 0) showTotal(cached);
    } catch {}
    setInterval(() => { if (!document.hidden) refreshTotal(); }, 15000);
    document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshTotal(); });
  }

  // Use the same reporting identities for old page links and Ajrak section navigation.
  const ajrak = document.documentElement.hasAttribute('data-ajrak');
  function sectionTarget() {
    const hero = document.querySelector('.intro[data-section]');
    const section = hero?.dataset.section || 'home';
    const pages = {home:'index', about:'about', research:'research', papers:'research', teaching:'teaching',
      'all-projects':'projects', 'research-apps':'research-apps', 'lecture-apps':'lecture-apps', apps:'apps', almari:'almari'};
    const name = pages[section];
    if (name) return new URL(name + '.html', location.href);
    // Project overview and actual app opens have different reporting paths.
    return new URL('overview/' + encodeURIComponent(section) + '.html', location.href);
  }
  let firstView = true;
  async function opened() {
    const source = firstView ? entrySource() : 'internal';
    firstView = false;
    await record('page', ajrak ? sectionTarget() : location, document.title, source);
    await refreshTotal();
  }

  // A route or anchor change stays in the current document. History restores
  // from the browser's page cache also skip the initial script execution.
  window.addEventListener('hashchange', opened);
  window.addEventListener('pageshow', event => { if (event.persisted) opened(); });

  function activated(event) {
    if (!event.isTrusted || (event.type === 'auxclick' ? event.button !== 1 : event.button !== 0)) return;
    const link = event.target.closest?.('a[href],area[href]');
    if (!link) return;
    const target = new URL(link.getAttribute('href'), document.baseURI);
    if (!/^https?:$/.test(target.protocol)) return;
    const internal = target.origin === location.origin && target.pathname.startsWith(portfolioPath);
    const sameDocument = target.origin === location.origin && target.pathname === location.pathname && target.search === location.search;
    const currentTab = !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey &&
      event.button === 0 && ['', '_self', '_top', '_parent'].includes((link.target || '').toLowerCase());
    if (!link.hasAttribute('download') && sameDocument && currentTab && target.href.includes('#')) {
      // Re-selecting the current hash generates neither a load nor a hashchange.
      if (target.hash === location.hash && !event.defaultPrevented) opened();
      return;
    }
    // Internal HTML records its own load, including when opened in a new tab.
    if (internal && !link.hasAttribute('download') && /(?:\/|\.html?)$/i.test(target.pathname)) return;
    Promise.resolve(record('link', target, link.getAttribute('aria-label') || link.textContent || link.title))
      .then(refreshTotal);
  }

  if (status && !document.prerendering) refreshTotal();
  if (document.prerendering) document.addEventListener('prerenderingchange', opened, { once: true });
  else opened();
  document.addEventListener('click', activated, true);
  document.addEventListener('auxclick', activated, true);
})();

(() => {
  const logos = [
    '.aff-logo img', 'img[src*="ajrak/"][src$=".webp"]', '.logos img', '.partner-marks img',
    'img.logo', 'img#logo', 'img.ncsa', 'img#ncsa-mark', 'img.brand-logo', 'img.eagleMark',
    'img.falcon', 'img[data-bundle-src*="eagle"]', 'img[alt*="logo" i]', 'img[alt*="crest" i]',
    'img[alt*="emblem" i]', 'img[alt*="Minhaj Fon Gas"]', 'img[alt="Air University"]',
    'img[alt*="National Cyber Security Academy"]'
  ].join(',');
  if (document.currentScript?.hasAttribute('data-standalone') || location.pathname.endsWith('/apps/NCSA/ncsa_4.html')) return;
  const styles = document.createElement('style');
  styles.textContent = logos + ',.aff-logo,.partner-marks .mark {background-color:transparent!important;background-image:none!important}';
  document.head.append(styles);
  const processed = new WeakMap();
  const cache = new Map();
  function clearMatte(img) {
    if (!img.matches(logos) || !img.complete || !img.naturalWidth) return;
    const src = img.currentSrc || img.src;
    if (processed.get(img) === src) return;
    processed.set(img, src);
    if (!cache.has(src)) {
      const canvas = document.createElement('canvas');
      canvas.width = img.naturalWidth;
      canvas.height = img.naturalHeight;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(img, 0, 0);
      let pixels;
      try { pixels = ctx.getImageData(0, 0, canvas.width, canvas.height); }
      catch { return; }
      let changed = false;
      const data = pixels.data;
      for (let i = 0; i < data.length; i += 4) {
        if (!data[i + 3]) continue;
        const neutral = Math.min(data[i], data[i + 1], data[i + 2]);
        if (neutral <= 230) continue;
        const keep = Math.max(0, (250 - neutral) / 20);
        for (let channel = i; keep > 0 && channel < i + 3; channel++) {
          data[channel] = (data[channel] - 255 * (1 - keep)) / keep;
        }
        data[i + 3] *= keep;
        changed = true;
      }
      if (changed) ctx.putImageData(pixels, 0, 0);
      cache.set(src, changed ? canvas.toDataURL('image/png') : null);
    }
    const clean = cache.get(src);
    if (clean) {
      processed.set(img, clean);
      img.src = clean;
    }
  }
  document.addEventListener('load', event => {
    if (event.target instanceof HTMLImageElement) clearMatte(event.target);
  }, true);
  document.querySelectorAll(logos).forEach(clearMatte);
})();

/* Each top-level app ends with one signature. The home and analytics
   templates include the same markup directly, even before scripts load. */
(() => {
  if (self !== top) return;
  function signFooter(credit,heart) {
    const author = document.createElement('strong');
    const given = document.createElement('bdi');
    const family = document.createElement('bdi');
    given.textContent = 'Adnan';
    family.textContent = 'Bashir';
    author.append(given, ' ', family);
    credit.replaceChildren('Designed with ', heart, ' by ', author);
  }
  const existing = document.getElementById('portfolio-credit');
  if (existing) {
    const heart = existing.querySelector('span');
    if (heart && /^designed with .* by adnan bashir$/i.test(existing.textContent.trim())) signFooter(existing,heart);
    return;
  }
  const sheet = document.createElement('link');
  sheet.rel = 'stylesheet';
  sheet.href = new URL('ajrak/footer.css?v=signature3', document.currentScript.src);
  document.head.append(sheet);

  const credit = document.createElement('div');
  credit.id = 'portfolio-credit';
  credit.dir = 'ltr';
  credit.innerHTML = 'Designed with <span role="img" aria-label="love">♥</span>';
  signFooter(credit,credit.querySelector('span'));

  // Leave logos, navigation and source credits in their original locations.
  const legacy = '.credit, .azureCredit .azureWrap > span:first-child, footer.introFoot .sign, footer.subfoot > span:first-child';
  function retireSignatures(root) {
    for (const el of root.querySelectorAll(legacy)) {
      // A full-screen scoreboard has its own signature inside the dialog.
      if (el.closest('dialog')) continue;
      if (/^designed.*adnan bashir[.]?$/i.test(el.textContent.trim())) {
        el.style.setProperty('display', 'none', 'important');
      }
    }
  }
  retireSignatures(document);
  // These two apps re-render their own footers during navigation.
  for (const root of document.querySelectorAll('main#app, footer#foot')) {
    new MutationObserver(() => retireSignatures(root))
      .observe(root, {childList:true, subtree:true});
  }

  // A fixed-height game or slide deck owns the whole body. Put its credit
  // below the viewport so it never covers controls or takes a grid row.
  const html = document.documentElement;
  const body = getComputedStyle(document.body);
  const clipped = value => value === 'hidden' || value === 'clip';
  if (clipped(body.overflowY) || clipped(getComputedStyle(html).overflowY) ||
      (body.display.includes('flex') && body.flexDirection.startsWith('row'))) {
    html.style.overflowY = 'auto';
    html.append(credit);
  } else {
    document.body.append(credit);
  }
})();
