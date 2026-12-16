// Keep each viewer's tab order across the portfolio and embedded app headers.
(() => {
  const nav = document.querySelector('header.wrap nav');
  if (!nav) return;
  const links = new Map([...nav.querySelectorAll('a')].map(link => [link.hash, link]));
  const defaults = [...links.keys()];
  const key = 'adnan-portfolio.tab-order.v1';
  const opener = document.createElement('button');

  function apply(order) {
    // Keep the original anchors and their active state. Newly added tabs go last.
    const valid = Array.isArray(order) ? order.filter(id => links.has(id)) : [];
    for (const id of new Set([...valid, ...defaults])) {
      nav.insertBefore(links.get(id), opener.parentNode ? opener : null);
    }
  }
  function restore() {
    try { apply(JSON.parse(localStorage.getItem(key))); }
    catch { apply(defaults); }
  }
  restore();
  window.addEventListener('storage', event => {
    if (event.key === key || event.key === null) restore();
  });
  window.addEventListener('pageshow', event => { if (event.persisted) restore(); });

  // An app header is a short iframe. Keep the editor on full portfolio pages.
  if (window.top !== window || typeof HTMLDialogElement === 'undefined') return;
  opener.type = 'button';
  opener.className = 'arrange-tabs';
  opener.title = 'Arrange tabs';
  opener.setAttribute('aria-label', 'Arrange tabs');
  opener.setAttribute('aria-haspopup', 'dialog');
  opener.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 20V4m-3 3 3-3 3 3M12 6h10M12 12h7M12 18h4"/></svg>';
  nav.append(opener);

  opener.addEventListener('click', () => {
    const dialog = document.createElement('dialog');
    dialog.className = 'tab-editor';
    dialog.setAttribute('aria-labelledby', 'tab-editor-title');
    dialog.setAttribute('aria-describedby', 'tab-editor-note');
    dialog.innerHTML = `
      <h2 id="tab-editor-title">Arrange tabs</h2>
      <p id="tab-editor-note">Your order is saved in this browser.</p>
      <ol></ol>
      <div role="status" class="tab-feedback"></div>
      <div class="tab-actions">
        <button type="button" class="tab-reset">Reset to default</button>
        <button type="button" class="tab-cancel">Cancel</button>
        <button type="button" class="tab-save">Save</button>
      </div>`;
    const list = dialog.querySelector('ol');
    const feedback = dialog.querySelector('[role=status]');
    let draft = [...nav.querySelectorAll('a')].map(link => link.hash);
    function draw() {
      list.replaceChildren();
      draft.forEach((id, index) => {
        const name = links.get(id).textContent.trim();
        const row = document.createElement('li');
        const label = document.createElement('span');
        label.textContent = name;
        row.append(label);
        for (const step of [-1, 1]) {
          const button = document.createElement('button');
          const target = index + step;
          const hint = 'Move ' + name + (step < 0 ? ' up' : ' down');
          button.type = 'button';
          button.title = hint;
          button.setAttribute('aria-label', hint);
          button.textContent = step < 0 ? '↑' : '↓';
          button.disabled = target < 0 || target >= draft.length;
          button.addEventListener('click', () => {
            [draft[index], draft[target]] = [draft[target], draft[index]];
            draw();
            const buttons = list.children[target].querySelectorAll('button');
            const next = buttons[step < 0 ? 0 : 1];
            (next.disabled ? list.children[target].querySelector('button:enabled') : next).focus();
            feedback.textContent = name + ', position ' + (target + 1) + ' of ' + draft.length;
          });
          row.append(button);
        }
        list.append(row);
      });
    }
    dialog.querySelector('.tab-reset').onclick = () => {
      draft = [...defaults];
      draw();
      feedback.textContent = 'Default order restored. Select Save to keep it.';
    };
    dialog.querySelector('.tab-cancel').onclick = () => dialog.close();
    dialog.querySelector('.tab-save').onclick = () => {
      apply(draft);
      try { localStorage.setItem(key, JSON.stringify(draft)); }
      catch {
        dialog.querySelector('#tab-editor-note').textContent = 'Browser storage is unavailable. Changes apply to this page only.';
        dialog.querySelector('.tab-cancel').textContent = 'Close';
        return;
      }
      dialog.close();
    };
    draw();
    document.body.append(dialog);
    dialog.addEventListener('close', () => dialog.remove(), {once: true});
    dialog.showModal();
  });
})();
