'use strict';
(() => {
  for (const figure of document.querySelectorAll('.code-viewer')) {
    const controls = figure.querySelector('.code-controls');
    const code = figure.querySelector('pre > code');
    const status = controls.querySelector('[role=status]');
    const wrap = controls.querySelector('[data-code-action=wrap]');
    const copy = controls.querySelector('[data-code-action=copy]');
    wrap.addEventListener('click', () => {
      const on = wrap.getAttribute('aria-pressed') !== 'true';
      wrap.setAttribute('aria-pressed', String(on));
      figure.classList.toggle('wrap-code', on);
      if (on) figure.querySelector('pre').scrollLeft = 0;
    });
    copy.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(code.textContent);
        status.textContent = 'Code copied.';
      } catch {
        const selection = window.getSelection();
        const range = document.createRange();
        range.selectNodeContents(code);
        if (selection) {
          selection.removeAllRanges();
          selection.addRange(range);
          status.textContent = 'Code selected. Use your device’s Copy command.';
        } else {
          status.textContent = 'Clipboard unavailable. Select the code to copy it.';
        }
      }
    });
    controls.hidden = false;
  }
})();
