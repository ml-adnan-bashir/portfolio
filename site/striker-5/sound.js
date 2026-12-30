(() => {
  'use strict';
  const button = document.getElementById('lounge-sound-toggle');
  const status = document.getElementById('lounge-sound-status');
  const music = document.getElementById('lounge-music');
  if (!button || !status || !music) return;
  const videos = Array.from(document.querySelectorAll('.venue video'));
  let enabled = false;
  let revision = 0;
  music.volume = 0.55;

  function show(message = '') {
    button.textContent = enabled ? 'Sound on' : 'Sound off';
    button.setAttribute('aria-pressed', String(enabled));
    button.setAttribute('aria-label', `Turn ${enabled ? 'off' : 'on'} tabla and dhol background music`);
    status.textContent = message;
  }

  function update() {
    const current = ++revision;
    const videoPlaying = videos.some(video => !video.paused && !video.ended);
    if (!enabled || document.hidden || videoPlaying) {
      music.pause();
      show(enabled && videoPlaying ? 'Music pauses while a video plays.' : '');
      return;
    }
    show();
    try {
      if (music.error) music.load();
      Promise.resolve(music.play()).then(() => {
        if (current === revision) show();
      }).catch(() => {
        if (current !== revision) return;
        enabled = false;
        music.pause();
        show('Tap Sound off to try playing the music again.');
      });
    } catch {
      enabled = false;
      music.pause();
      show('Music could not start. Tap Sound off to retry.');
    }
  }

  button.addEventListener('click', () => { enabled = !enabled; update(); });
  document.addEventListener('visibilitychange', update);
  for (const video of videos) {
    for (const event of ['play', 'pause', 'ended']) video.addEventListener(event, update);
  }
  music.addEventListener('error', () => {
    if (!enabled) return;
    ++revision;
    enabled = false;
    music.pause();
    show('Music could not load. Tap Sound off to retry.');
  });
  window.addEventListener('pagehide', () => {
    ++revision;
    enabled = false;
    music.pause();
    show();
  });
})();
