import {icon} from './icons.js';
import {request} from './api.js';

for (const form of document.querySelectorAll('[data-discovery-action]')) {
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const button = event.submitter;
    if (!button || button.disabled || form.dataset.busy) return;
    const status = form.closest('.discovery-result').querySelector('.discovery-action-status');
    const buttons = [...form.querySelectorAll('button')];
    const action = button.value;
    const pending = request(form.getAttribute('action'), form, button);
    form.dataset.busy = 'true';
    buttons.forEach(control => control.disabled = true);
    status.textContent = 'در حال ثبت…';
    status.removeAttribute('data-error');
    try {
      const data = await pending;
      status.textContent = data.message;
      if (typeof data.favorite === 'boolean') {
        button.setAttribute('aria-pressed', String(data.favorite));
        if (form.dataset.addUrl) {
          form.setAttribute('action', data.favorite ? form.dataset.removeUrl : form.dataset.addUrl);
        } else {
          button.value = (data.favorite ? 'unfavorite:' : 'favorite:') + action.split(':')[1];
        }
      }
      if (data.remaining_due_count !== undefined) {
        document.querySelectorAll('.count').forEach(count => count.textContent = data.remaining_due_count.toLocaleString('fa-IR'));
      }
      if (button.hasAttribute('data-save-once') && !data.pending_approval) {
        button.dataset.saved = 'true';
        button.append(icon('check'));
        button.setAttribute('aria-label', button.textContent.trim() + '؛ اضافه شده');
        button.title = 'اضافه شده';
      }
      if (data.target_url) {
        const link = document.createElement('a');
        link.href = data.target_url;
        link.textContent = data.target_label || 'دیدن شعر';
        status.append(' ', link);
      }
    } catch (error) {
      status.textContent = error.message;
      status.setAttribute('data-error', '');
      if (error.code === 'login_required') {
        const link = document.createElement('a');
        link.href = '/login/?next=' + encodeURIComponent(location.pathname + location.search);
        link.textContent = 'ورود دوباره';
        status.append(' ', link);
      }
    } finally {
      buttons.forEach(control => control.disabled = control.dataset.saved === 'true');
      delete form.dataset.busy;
    }
  });
}

for (const button of document.querySelectorAll('[data-discovery-copy]')) {
  button.addEventListener('click', async () => {
    const section = button.closest('.discovery-result');
    const rows = JSON.parse(section.querySelector('script[type="application/json"]').textContent);
    const text = rows.map(row => row.filter(Boolean).join('\n')).join('\n\n');
    const status = section.querySelector('.discovery-copy-status');
    const fallback = section.querySelector('.discovery-copy-fallback');
    fallback.hidden = true;
    try {
      await navigator.clipboard.writeText(text);
      status.textContent = 'متن شعر کپی شد.';
    } catch {
      fallback.value = text;
      fallback.hidden = false;
      fallback.focus();
      fallback.select();
      status.textContent = 'متن آماده است؛ آن را از کادر کپی کنید.';
    }
  });
}

const poetInput = document.getElementById('discovery-poet');
const poetList = document.getElementById('poet-suggestions');
if (poetInput && poetList) {
  const authors = [...document.querySelectorAll('#discovery-poets option')].map(option => option.value);
  const normalize = text => text.normalize('NFKC').replace(/[يى]/g, 'ی').replace(/ك/g, 'ک').replace(/[\s\u200c\u200d]/g, '');
  let active = -1;
  let matches = [];
  poetInput.removeAttribute('list');
  poetInput.setAttribute('role', 'combobox');
  poetInput.setAttribute('aria-autocomplete', 'list');
  poetInput.setAttribute('aria-controls', poetList.id);
  poetInput.setAttribute('aria-expanded', 'false');
  function close() {
    poetList.hidden = true;
    poetInput.setAttribute('aria-expanded', 'false');
    poetInput.removeAttribute('aria-activedescendant');
    active = -1;
  }
  function choose(index) {
    poetInput.value = matches[index];
    close();
    poetInput.focus();
  }
  function render() {
    const query = normalize(poetInput.value);
    matches = authors.filter(name => normalize(name).includes(query)).slice(0, 10);
    poetList.replaceChildren();
    active = -1;
    poetInput.removeAttribute('aria-activedescendant');
    for (const [index, name] of matches.entries()) {
      const option = document.createElement('li');
      option.id = 'poet-option-' + index;
      option.setAttribute('role', 'option');
      option.setAttribute('aria-selected', 'false');
      option.textContent = name;
      option.addEventListener('pointerdown', event => event.preventDefault());
      option.addEventListener('click', () => choose(index));
      poetList.append(option);
    }
    if (!matches.length) {
      const empty = document.createElement('li');
      empty.className = 'poet-no-match';
      empty.textContent = 'پیشنهادی پیدا نشد؛ می‌توانید همین نام را جست‌وجو کنید.';
      poetList.append(empty);
    }
    poetList.hidden = false;
    poetInput.setAttribute('aria-expanded', 'true');
  }
  poetInput.addEventListener('focus', render);
  poetInput.addEventListener('input', render);
  poetInput.addEventListener('keydown', event => {
    if (event.key === 'Escape') { event.preventDefault(); close(); return; }
    if (event.key === 'Tab') { close(); return; }
    if (['ArrowDown', 'ArrowUp'].includes(event.key)) {
      event.preventDefault();
      if (poetList.hidden) render();
      if (!matches.length) return;
      active = active < 0 ? (event.key === 'ArrowDown' ? 0 : matches.length - 1) : (active + (event.key === 'ArrowDown' ? 1 : matches.length - 1)) % matches.length;
      [...poetList.children].forEach((option, index) => option.setAttribute('aria-selected', String(index === active)));
      const option = poetList.children[active];
      poetInput.setAttribute('aria-activedescendant', option.id);
      option.scrollIntoView({block: 'nearest'});
    } else if (event.key === 'Enter' && !poetList.hidden && active >= 0) {
      event.preventDefault(); choose(active);
    }
  });
  poetInput.addEventListener('blur', close);
  document.addEventListener('pointerdown', event => {
    if (!event.target.closest('.poet-autocomplete')) close();
  });
}
