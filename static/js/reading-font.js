(() => {
  const root = document.documentElement;
  const guest = root.dataset.readerAccount !== 'yes';
  const allowed = ['simple', 'nastaliq'];
  const storageKey = 'divannameh-reading-font';
  if (guest) {
    try {
      const saved = localStorage.getItem(storageKey);
      if (allowed.includes(saved)) root.dataset.readingFont = saved;
    } catch { /* The visitor can still change the font for this page. */ }
  }
  document.addEventListener('DOMContentLoaded', () => {
    const forms = [...document.querySelectorAll('[data-font-picker]')];
    const sync = () => {
      for (const form of forms) {
        for (const button of form.querySelectorAll('button[name=reading_font]')) {
          button.setAttribute('aria-pressed', String(button.value === root.dataset.readingFont));
        }
      }
      const family = root.dataset.readingFont === 'simple' ? 'Parastoo' : 'NastaliqPoem';
      document.fonts.load('1em ' + family).then(() => window.dispatchEvent(new Event('resize')));
    };
    for (const form of forms) {
      form.hidden = false;
      form.addEventListener('submit', async event => {
        event.preventDefault();
        const font = event.submitter?.value;
        if (!allowed.includes(font) || forms.some(item => item.getAttribute('aria-busy') === 'true')) return;
        const previous = root.dataset.readingFont;
        root.dataset.readingFont = font;
        sync();
        const status = form.querySelector('[role=status]');
        status.removeAttribute('data-error');
        if (guest) {
          try {
            localStorage.setItem(storageKey, font);
            status.textContent = 'قلم شعر برای این مرورگر ذخیره شد.';
          } catch { status.textContent = 'قلم برای این صفحه تغییر کرد؛ ذخیره‌سازی مرورگر در دسترس نیست.'; }
          return;
        }
        const body = new FormData(form, event.submitter);
        for (const item of forms) {
          item.setAttribute('aria-busy', 'true');
          item.querySelectorAll('button').forEach(button => { button.disabled = true; });
        }
        status.textContent = 'در حال ذخیره…';
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 15000);
        try {
          const response = await fetch(form.getAttribute('action'), {method: 'POST', body, credentials: 'same-origin',
            headers: {'Accept': 'application/json', 'X-CSRFToken': body.get('csrfmiddlewaretoken')}, signal: controller.signal});
          if (response.redirected) throw new Error('برای ذخیرهٔ قلم، دوباره وارد حساب شوید.');
          if (!response.headers.get('Content-Type')?.includes('application/json')) throw new Error('ذخیرهٔ قلم انجام نشد. دوباره تلاش کنید.');
          const data = await response.json();
          if (!response.ok || !allowed.includes(data.reading_font)) throw new Error(data.message || 'ذخیرهٔ قلم انجام نشد.');
          root.dataset.readingFont = data.reading_font;
          sync();
          status.textContent = data.message;
        } catch (error) {
          root.dataset.readingFont = previous;
          sync();
          status.setAttribute('data-error', '');
          status.textContent = error.name === 'AbortError' ? 'ذخیرهٔ قلم طول کشید؛ دوباره تلاش کنید.' : error.message;
        } finally {
          clearTimeout(timeout);
          for (const item of forms) {
            item.removeAttribute('aria-busy');
            item.querySelectorAll('button').forEach(button => { button.disabled = false; });
          }
        }
      });
    }
    window.addEventListener('storage', event => {
      if (guest && event.key === storageKey && allowed.includes(event.newValue)) {
        root.dataset.readingFont = event.newValue;
        sync();
      }
    });
    sync();
  });
})();
