const frame = window.frameElement;
if (frame) {
  const active = [...document.querySelectorAll('nav a')].find(link => link.hash === location.hash);
  active?.setAttribute('aria-current', 'location');
  const resize = () => {
    const height = Math.ceil(document.querySelector('header').getBoundingClientRect().bottom);
    if (height > 0) frame.ownerDocument.documentElement.style.setProperty('--portfolio-header-height', height + 'px');
  };
  new ResizeObserver(resize).observe(document.body);
  document.fonts.ready.then(resize);
  resize();
}
