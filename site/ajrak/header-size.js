(() => {
  const frame = window.frameElement;
  if (!frame) return;

  const group = ['#research-apps', '#lecture-apps', '#misc-apps', '#almari', '#all-projects'].includes(location.hash)
    ? '#apps' : location.hash;
  const active = [...document.querySelectorAll('nav a')].find(link => link.hash === group);
  active?.setAttribute('aria-current', 'location');

  const parentRoot = frame.ownerDocument.documentElement;
  const parentWindow = frame.ownerDocument.defaultView;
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
