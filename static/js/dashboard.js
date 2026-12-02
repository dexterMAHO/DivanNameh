import {request} from './api.js';

const notebook = document.getElementById('today-notebook');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
if (notebook) {
  const date = notebook.querySelector('.today-date');
  date.textContent = new Intl.DateTimeFormat('fa-IR', {day: 'numeric', month: 'long', timeZone: 'Asia/Tehran'}).format(new Date(date.dateTime));
  const tabs = [...notebook.querySelectorAll('.today-tabs a')];
  const leaves = ['review', 'discover'];
  let turn;
  const show = (leaf, focus = false, animate = true) => {
    notebook.dataset.leaf = leaf;
    for (const [index, tab] of tabs.entries()) {
      const selected = leaves[index] === leaf;
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
      tab.removeAttribute('aria-current');
      document.getElementById('today-' + leaves[index]).hidden = !selected;
      if (selected && focus) tab.focus();
    }
    turn?.cancel();
    if (animate && !reducedMotion.matches) {
      turn = document.getElementById('today-' + leaf).animate([
        {opacity: .3, transform: `perspective(900px) rotateY(${leaf === 'discover' ? -7 : 7}deg)`},
        {opacity: 1, transform: 'perspective(900px) rotateY(0)'},
      ], {duration: 260, easing: 'cubic-bezier(.2,.8,.2,1)'});
    }
    window.dispatchEvent(new Event('resize'));
  };
  notebook.querySelector('.today-tabs').setAttribute('role', 'tablist');
  for (const [index, tab] of tabs.entries()) {
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-controls', 'today-' + leaves[index]);
    document.getElementById('today-' + leaves[index]).setAttribute('role', 'tabpanel');
    tab.addEventListener('click', event => { event.preventDefault(); show(leaves[index]); });
    tab.addEventListener('keydown', event => {
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
      event.preventDefault();
      show(event.key === 'Home' ? 'review' : event.key === 'End' ? 'discover' : leaves[1 - index], true);
    });
  }
  notebook.querySelector('[data-turn]').addEventListener('click', event => {
    event.preventDefault(); show('discover', true);
  });
  let touch;
  notebook.querySelector('.today-binding').addEventListener('touchstart', event => {
    if (event.target.closest('a, button, input, form') || event.touches.length !== 1) { touch = null; return; }
    touch = {x: event.touches[0].clientX, y: event.touches[0].clientY};
  }, {passive: true});
  notebook.querySelector('.today-binding').addEventListener('touchend', event => {
    if (!touch || !event.changedTouches.length) return;
    const dx = event.changedTouches[0].clientX - touch.x;
    const dy = event.changedTouches[0].clientY - touch.y;
    touch = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5 && !window.getSelection()?.toString()) {
      show(dx > 0 ? 'discover' : 'review');
    }
  }, {passive: true});
  notebook.querySelector('.today-binding').addEventListener('touchcancel', () => { touch = null; }, {passive: true});
  show(notebook.dataset.leaf, false, false);

  const save = document.getElementById('today-save');
  save?.addEventListener('submit', async event => {
    event.preventDefault();
    const button = event.submitter;
    if (!button || save.getAttribute('aria-busy') === 'true') return;
    const status = document.getElementById('today-save-feedback');
    const pending = request(save.getAttribute('action'), save, button);
    save.setAttribute('aria-busy', 'true');
    const buttons = [...save.querySelectorAll('button')];
    buttons.forEach(control => { control.disabled = true; });
    try {
      const data = await pending;
      if (data.treasury_state) {
        for (const control of buttons) {
          const type = control.value === 'library-all' ? 'saved_positions' : 'memory_positions';
          const done = data.treasury_state[type].length === Number(save.dataset.rowCount);
          control.setAttribute('aria-pressed', String(done));
          const label = control.value === 'library-all' ? (done ? 'در خانه اشعار ذخیره شده' : 'ذخیره در خانه اشعار') : (done ? 'در فهرست حفظ' : 'افزودن به حفظ');
          control.setAttribute('aria-label', label);
          control.title = label;
        }
      }
      status.textContent = data.message;
      status.removeAttribute('data-error');
    } catch (error) {
      status.textContent = error.message;
      status.setAttribute('data-error', '');
    } finally {
      buttons.forEach(control => { control.disabled = false; });
      save.removeAttribute('aria-busy');
    }
  });
}

const rail = document.querySelector('.recent-poems-rail');
if (rail) {
  const controls = document.querySelector('.recent-rail-controls');
  controls.hidden = false;
  const previous = controls.querySelector('[data-rail=previous]');
  const next = controls.querySelector('[data-rail=next]');
  const update = () => {
    const offset = Math.abs(rail.scrollLeft);
    previous.disabled = offset < 2;
    next.disabled = offset >= rail.scrollWidth - rail.clientWidth - 2;
  };
  controls.addEventListener('click', event => {
    const button = event.target.closest('[data-rail]');
    if (!button) return;
    rail.scrollBy({left: (button === next ? -1 : 1) * (rail.querySelector('article').offsetWidth + 24),
      behavior: reducedMotion.matches ? 'instant' : 'smooth'});
  });
  rail.addEventListener('scroll', update, {passive: true});
  new ResizeObserver(update).observe(rail);
  let loading = false;
  rail.addEventListener('click', async event => {
    const more = event.target.closest('.recent-load-more');
    if (!more) return;
    event.preventDefault();
    if (loading) return;
    loading = true;
    more.setAttribute('aria-disabled', 'true');
    more.setAttribute('aria-busy', 'true');
    const status = document.getElementById('recent-feedback');
    try {
      const data = await request(more.href);
      const last = more.previousElementSibling;
      more.insertAdjacentHTML('beforebegin', data.html);
      if (data.next_url) more.href = data.next_url;
      else {
        more.remove();
        last.nextElementSibling?.querySelector('h3 a')?.focus({preventScroll: true});
      }
      last.nextElementSibling?.scrollIntoView({block: 'nearest', inline: 'start', behavior: reducedMotion.matches ? 'instant' : 'smooth'});
      status.textContent = 'برگ‌های بعدی به نوار اضافه شدند.';
      status.removeAttribute('data-error');
      window.dispatchEvent(new Event('resize'));
      update();
    } catch (error) {
      status.textContent = error.message;
      status.setAttribute('data-error', '');
    } finally {
      loading = false;
      more.removeAttribute('aria-disabled');
      more.removeAttribute('aria-busy');
    }
  });
  update();
}
