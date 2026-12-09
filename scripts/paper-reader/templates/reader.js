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
})();
