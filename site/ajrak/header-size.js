(() => {
  const frame = window.frameElement;
  if (!frame) return;

  const group = ['#research-apps', '#lecture-apps', '#misc-apps', '#almari', '#all-projects'].includes(location.hash)
    ? '#apps' : location.hash;
  // The direct course link has no hash. Check its path for both versions
  // of Pages, including older uploads that still pass the Lecture Apps hash.
  const craft = document.querySelector(location.hash === '#toolkit' ? 'nav .toolkit-tab' : 'nav .cybercraft-tab');
  const parentPath = frame.ownerDocument.location.pathname.replace(/\/$/, '/index.html');
  const active = craft?.pathname === parentPath ? craft :
    [...document.querySelectorAll('nav a[href*="#"]')].find(link => link.hash === group);
  active?.setAttribute('aria-current', 'location');

  const parentRoot = frame.ownerDocument.documentElement;
  const parentWindow = frame.ownerDocument.defaultView;
  // The header also runs on the branch version of Pages, where the original
  // upload can be served before the staged version has finished deploying.
  const titles = JSON.parse(document.getElementById('app-titles')?.textContent || '{}');
  const appDocument = frame.ownerDocument;
  const pathname = parentWindow.location.pathname.replace(/\/$/, '/index.html');
  const path = Object.keys(titles).find(key => new URL(key, location.href).pathname === pathname);
  function formatApp() {
    // Some uploads are served directly from the branch. Format the byline
    // there too, without touching links, code samples or embedded datasets.
    const properNames = text => text.replace(/\badnan bashir\b/gi, 'ADNAN BASHIR')
                                    .replace(/\bbashir benchmark\b/gi, 'Bashir Benchmark');
    const text = appDocument.createTreeWalker(appDocument.body, NodeFilter.SHOW_TEXT);
    for (let node = text.nextNode(); node; node = text.nextNode()) {
      if (node.parentElement.closest('script,style,pre,code,textarea,[contenteditable]')) continue;
      const label = properNames(node.data);
      if (label !== node.data) node.data = label;
    }
    for (const attr of ['aria-label', 'alt']) {
      for (const el of appDocument.querySelectorAll('[' + attr + ']')) {
        const old = el.getAttribute(attr);
        const label = properNames(old);
        if (old !== label) el.setAttribute(attr, label);
      }
    }
    if (!path) return;
    const app = titles[path];
    // OLinear updates the tab on every chapter change. Keep the chapter.
    const chapter = appDocument.title.match(/^(.+) · OLinear Paper Lab$/);
    const title = chapter ? chapter[1] + ' · ' + app.title : app.title;
    if (appDocument.title !== title) appDocument.title = title;
    if (path === 'research-apps/olinear.html') {
      const tab = appDocument.head.querySelector('title');
      new MutationObserver(() => {
        const current = appDocument.title;
        const next = current.replace(/ · OLinear Paper Lab$/, ' · ' + app.title);
        if (current !== next) appDocument.title = next;
      }).observe(tab, {childList: true, characterData: true, subtree: true});
    }
    if (!app.heading) return;
    // Leave lesson prompts, results and other headings controlled by the app alone.
    for (const h1 of appDocument.querySelectorAll('h1')) {
      if (h1.textContent.trim().replace(/\s+/g, ' ') === app.heading) {
        h1.textContent = app.replacement;
        break;
      }
    }
  }
  if (appDocument.readyState === 'loading') {
    appDocument.addEventListener('DOMContentLoaded', formatApp, {once: true});
  } else formatApp();
  const header = document.querySelector('header');
  const ancestors = [];
  for (let node = frame.parentElement; node; node = node.parentElement) ancestors.push(node);

  const zoomOf = node => Number.parseFloat(parentWindow.getComputedStyle(node).zoom) || 1;
  function setProperty(name, value) {
    if (parentRoot.style.getPropertyValue(name) !== value) parentRoot.style.setProperty(name, value);
  }

  function resize() {
    // Preserve the app's reading size while matching Home's actual viewport.
    const pageZoom = ancestors.reduce((zoom, node) => zoom * zoomOf(node), 1);
    setProperty('--portfolio-header-inverse-zoom', String(1 / pageZoom));
    setProperty('--portfolio-header-width', parentWindow.innerWidth + 'px');
    // Home's vw units include the scrollbar, while its content width excludes
    // it. Mirror both so navigation gaps and breakpoints match at every width.
    const gutter = Math.max(0, parentWindow.innerWidth - parentRoot.getBoundingClientRect().width);
    const padding = gutter + 'px';
    if (document.documentElement.style.paddingRight !== padding) document.documentElement.style.paddingRight = padding;

    const height = Math.ceil(header.getBoundingClientRect().bottom);
    if (height > 0) {
      setProperty('--portfolio-header-height', height + 'px');
      // This space belongs to html, outside any body-only zoom.
      setProperty('--portfolio-header-gap', Math.ceil(height / zoomOf(parentRoot)) + 'px');
    }

    // A fixed frame escapes app overflow clipping. Follow the document edge
    // so it scrolls away exactly like Home's header, rather than staying fixed.
    const rootRect = parentRoot.getBoundingClientRect();
    const frameRect = frame.getBoundingClientRect();
    for (const [axis, edge] of [['x', 'left'], ['y', 'top']]) {
      const name = '--portfolio-header-' + axis;
      const current = Number.parseFloat(parentRoot.style.getPropertyValue(name)) || 0;
      const offset = current + rootRect[edge] - frameRect[edge];
      if (Math.abs(offset - current) > 0.1) setProperty(name, offset + 'px');
    }
  }

  let pending = false;
  function scheduleResize() {
    if (pending) return;
    pending = true;
    // Keep updates running when the header itself has scrolled off screen.
    parentWindow.requestAnimationFrame(() => {
      pending = false;
      resize();
    });
  }

  new ResizeObserver(scheduleResize).observe(document.body);
  const observer = new MutationObserver(scheduleResize);
  for (const node of ancestors) observer.observe(node, {attributes: true, attributeFilter: ['style', 'class']});
  parentWindow.addEventListener('resize', scheduleResize);
  parentWindow.addEventListener('scroll', scheduleResize, {passive: true});
  window.addEventListener('resize', scheduleResize);
  document.fonts.ready.then(scheduleResize);
  resize();
})();
