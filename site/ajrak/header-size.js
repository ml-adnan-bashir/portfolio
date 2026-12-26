(() => {
  const frame = window.frameElement;
  if (!frame) return;

  const group = ['#research-apps', '#lecture-apps', '#misc-apps', '#almari', '#all-projects'].includes(location.hash)
    ? '#apps' : location.hash;
  // The direct course link has no hash. Check its path for both versions
  // of Pages, including older uploads that still pass the Lecture Apps hash.
  const craft = document.querySelector(location.hash === '#toolkit' ? 'nav .toolkit-tab' : location.hash === '#oth' ? 'nav .on-house-tab' : 'nav .cybercraft-tab');
  const parentPath = frame.ownerDocument.location.pathname.replace(/\/$/, '/index.html');
  const active = (craft?.pathname === parentPath || (location.hash === '#oth' && parentPath.includes('/on-the-house/'))) ? craft :
    [...document.querySelectorAll('nav a[href*="#"]')].find(link => link.hash === group);
  active?.setAttribute('aria-current', 'location');

  const panel = new URLSearchParams(location.search).get('panel');
  if (panel === 'rail') {
    const parent = frame.ownerDocument.documentElement;
    const root = document.documentElement;
    function alignRail(){
      const style = frame.ownerDocument.defaultView.getComputedStyle(parent);
      root.style.setProperty('--app-rail-inset', style.getPropertyValue('--portfolio-rail-inset').trim() || '0px');
      root.style.setProperty('--app-rail-col', style.getPropertyValue('--portfolio-rail-col').trim() || '12px');
      root.toggleAttribute('data-rail-compact', frame.ownerDocument.defaultView.innerWidth <= 1050);
    }
    frame.ownerDocument.defaultView.addEventListener('resize',alignRail);
    alignRail();
    return;
  }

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
  const menu = document.querySelector('.menu-toggle');
  if (menu) menu.addEventListener('click',()=> {
    menu.setAttribute('aria-expanded',String(menu.getAttribute('aria-expanded') !== 'true'));
    scheduleResize();
  });
  let rail = appDocument.getElementById('portfolio-rail-frame');
  if (!rail) {
    rail = appDocument.createElement('iframe');
    rail.id = 'portfolio-rail-frame';
    rail.title = 'Portfolio sections';
    const railURL = new URL(location.href);
    railURL.searchParams.set('panel','rail');
    rail.src = railURL.href;
    appDocument.body.prepend(rail);
  }
  let sidebarHidden = false;
  try { sidebarHidden = parentWindow.sessionStorage.getItem('portfolio-sidebar-hidden') === 'true'; } catch {}
  const sidebarToggle = appDocument.createElement('button');
  sidebarToggle.id = 'portfolio-sidebar-toggle';
  sidebarToggle.type = 'button';
  sidebarToggle.setAttribute('aria-controls', 'portfolio-rail-frame');
  sidebarToggle.addEventListener('click', () => {
    sidebarHidden = !sidebarHidden;
    try { parentWindow.sessionStorage.setItem('portfolio-sidebar-hidden', String(sidebarHidden)); } catch {}
    resize();
    parentWindow.dispatchEvent(new parentWindow.Event('resize'));
  });
  appDocument.body.append(sidebarToggle);
  // Reserve real layout space; do not overlay app inputs or content.
  if (!appDocument.getElementById('portfolio-shared-rail-style')) {
    const style = appDocument.createElement('style');
    style.id = 'portfolio-shared-rail-style';
    style.textContent = `
      #portfolio-sidebar-toggle {
        position:fixed!important; left:12px!important; bottom:12px!important; z-index:100;
        width:auto!important; min-height:44px; margin:0!important; padding:8px 12px!important;
        border:1px solid #416d63!important; border-radius:6px; background:#f6f3e9!important;
        color:#284942!important; font:600 14px/1.4 Arial,sans-serif!important; cursor:pointer;
        zoom:var(--portfolio-header-inverse-zoom,1);
      }
      #portfolio-sidebar-toggle:focus-visible {outline:3px solid #8c2933;outline-offset:3px}
      #portfolio-sidebar-toggle[hidden],body.full #portfolio-sidebar-toggle {display:none!important}
      @media screen {
        html[data-portfolio-rail]:not(:has(body.full)) { border-left: var(--portfolio-rail-gap,0px) solid transparent !important; box-sizing:border-box!important; }
        #portfolio-rail-frame { position:fixed!important; display:block; left:0!important; top:var(--portfolio-rail-top,0px)!important; width:var(--portfolio-rail-width,0px)!important; height:calc(100dvh - var(--portfolio-rail-top,0px))!important; border:0!important; margin:0!important; padding:0!important; z-index:99; background:#f6f3e9; box-sizing:border-box; zoom:var(--portfolio-header-inverse-zoom,1); max-width:none!important; }
        html:not([data-portfolio-rail]) #portfolio-rail-frame,body.full #portfolio-rail-frame { display:none!important; }
        html[data-portfolio-rail] body.oth-framed #portfolio-header-frame { position:relative; left:calc(-1 * var(--portfolio-rail-gap)); width:var(--portfolio-header-width,100vw); max-width:none; transform:none; }
        html:has(body.full) { border-left:0!important; }
      }
      @media print { #portfolio-sidebar-toggle,#portfolio-rail-frame {display:none!important} html[data-portfolio-rail] {border-left:0!important} }
    `;
    appDocument.head.append(style);
  }
  const ancestors = [];
  for (let node = frame.parentElement; node; node = node.parentElement) ancestors.push(node);

  const zoomOf = node => Number.parseFloat(parentWindow.getComputedStyle(node).zoom) || 1;
  function setProperty(name, value) {
    if (parentRoot.style.getPropertyValue(name) !== value) parentRoot.style.setProperty(name, value);
  }

  function resize() {
    // Preserve the app's reading size while matching Home's actual viewport.
    const pageZoom = ancestors.reduce((zoom, node) => zoom * zoomOf(node), 1);
    const winWidth = parentWindow.innerWidth;
    const desktop = winWidth > 720;
    const compact = winWidth <= 1050;
    const clamp = (min,v,max)=>Math.max(min,Math.min(v,max));
    const inset = compact ? 0 : clamp(0,(winWidth - 1470)/4,70);
    const col = compact ? 8 : clamp(10,winWidth * .011,17);
    const railWidth = desktop && !sidebarHidden ? (compact ? clamp(116,winWidth*.145,146) : clamp(200,winWidth*.165,230)) + inset : 0;
    parentRoot.toggleAttribute('data-portfolio-rail',desktop && !sidebarHidden);
    sidebarToggle.hidden = !desktop;
    sidebarToggle.textContent = sidebarHidden ? '☰ Show sidebar' : '‹ Hide sidebar';
    sidebarToggle.setAttribute('aria-expanded', String(!sidebarHidden));
    rail.inert = sidebarHidden || !desktop;
    setProperty('--portfolio-rail-width',railWidth+'px');
    setProperty('--portfolio-rail-gap',Math.ceil(railWidth/zoomOf(parentRoot))+'px');
    setProperty('--portfolio-rail-inset',inset+'px');
    setProperty('--portfolio-rail-col',col+'px');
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
      setProperty('--portfolio-rail-top', Math.max(0, height - parentWindow.scrollY) + 'px');
      // This space belongs to html, outside any body-only zoom.
      setProperty('--portfolio-header-gap', Math.ceil(height / zoomOf(parentRoot)) + 'px');
    }

    // A fixed frame escapes app overflow clipping. Follow the document edge
    // so it scrolls away exactly like Home's header, rather than staying fixed.
    if (appDocument.body.classList.contains('oth-framed')) return;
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
