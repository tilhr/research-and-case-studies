'use strict';
(() => {
  const root = document.documentElement;
  const prefs = {format:['reader','document'],theme:['system','light','dark'],size:['standard','large','extra']};
  for (const [key, options] of Object.entries(prefs)) {
    const control = document.getElementById(key);
    const storageKey = 'provenloom-reader-v1-' + key;
    let saved;
    try { saved = window.localStorage.getItem(storageKey); } catch {}
    const requested = key === 'format' ? new URLSearchParams(window.location.search).get('format') : null;
    function apply(value) {
      if (!options.includes(value)) value = options[0];
      control.value = value;
      root.dataset[key] = value;
      return value;
    }
    apply(options.includes(requested) ? requested : saved);
    control.addEventListener('change', () => {
      const value = apply(control.value);
      try { localStorage.setItem(storageKey, value); } catch {}
      if (key === 'format') {
        const address = new URL(window.location.href);
        address.searchParams.set('format', value);
        window.history.replaceState(null, '', address);
      }
      queueHighlight();
    });
  }
  document.getElementById('preferences').hidden = false;

  const article = document.getElementById('paper');
  const headings = [...article.querySelectorAll('h2[id], h3[id]')];
  const navLinks = [...document.querySelectorAll('.outline a[href^="#"]')];
  let queued = false;
  function highlight() {
    queued = false;
    const current = headings.filter(h => h.getBoundingClientRect().top <= 135).at(-1);
    for (const link of navLinks) {
      if (current && decodeURIComponent(link.hash.slice(1)) === current.id) link.setAttribute('aria-current','location');
      else link.removeAttribute('aria-current');
    }
  }
  function queueHighlight() {
    if (queued) return;
    queued = true;
    window.requestAnimationFrame(highlight);
  }
  window.addEventListener('scroll',queueHighlight,{passive:true});
  window.addEventListener('resize',queueHighlight);
  window.addEventListener('hashchange',queueHighlight);
  queueHighlight();
  for (const link of navLinks) {
    link.addEventListener('click', e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      const section = document.getElementById(decodeURIComponent(link.hash.slice(1)));
      const panel = link.closest('details.compact');
      if (panel) panel.open = false;
      if (section) window.requestAnimationFrame(() => {
        section.tabIndex = -1;
        section.focus({preventScroll:true});
      });
    });
  }

  let closed = [];
  window.addEventListener('beforeprint', () => {
    closed = [...article.querySelectorAll('details:not([open])')];
    for (const panel of closed) panel.open = true;
  });
  window.addEventListener('afterprint', () => {
    for (const panel of closed) panel.open = false;
    closed = [];
  });
  document.getElementById('print').addEventListener('click', () => window.print());

  const reader = document.getElementById('provenloom-reader');
  window.addEventListener('pageshow', () => {
    const current = Array.from(reader.options).find(option => option.defaultSelected);
    if (current) reader.value = current.value;
  });
  reader.addEventListener('change', () => {
    const chosen = reader.selectedOptions[0];
    if (!chosen) return;
    let fragment = window.location.hash;
    if (!fragment) {
      const section = [...document.querySelectorAll('article h2[id], article h3[id]')]
        .filter(heading => heading.getBoundingClientRect().top <= 120).at(-1);
      if (section) fragment = '#' + encodeURIComponent(section.id);
    }
    window.location.assign(chosen.value + fragment);
  });
})();
