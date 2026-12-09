'use strict';
(() => {
  const root = document.documentElement;
  const controls = document.getElementById('preferences');
  const prefs = {theme:['system','light','dark'],size:['standard','large','extra']};
  for (const [key, options] of Object.entries(prefs)) {
    const control = document.getElementById(key);
    const storageKey = 'provenloom-reader-v1-' + key;
    let saved;
    try {saved = localStorage.getItem(storageKey);} catch {}
    function apply(value) {
      if (!options.includes(value)) value = options[0];
      control.value = value;
      root.dataset[key] = value;
      return value;
    }
    apply(saved);
    control.addEventListener('change', () => {
      const value = apply(control.value);
      try {localStorage.setItem(storageKey, value);} catch {}
    });
  }
  controls.hidden = false;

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
