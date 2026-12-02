const form = document.getElementById('collection-add-form');
if (form) {
  const count = form.querySelector('[data-collection-count]');
  const clear = form.querySelector('[data-clear-choices]');
  const submit = form.querySelector('button[value=add]');
  const choices = [...form.querySelectorAll('input[type=checkbox]')];
  const groups = [...form.querySelectorAll('[data-choice-group]')];
  const selected = () => choices.filter(input => input.checked);
  const update = () => {
    const number = selected().length;
    if (count) count.textContent = number ? number.toLocaleString('fa-IR') + ' برگ انتخاب‌شده' : 'برگ‌های دلخواه را انتخاب کنید';
    if (clear) clear.hidden = !number;
    if (submit) submit.disabled = !number;
    for (const group of groups) {
      const visible = [...group.querySelectorAll('.collection-choice:not([hidden]) input')];
      const toggle = group.querySelector('[data-select-group]');
      if (toggle) {
        toggle.disabled = !visible.length;
        toggle.textContent = visible.length && visible.every(input => input.checked) ? 'برداشتن انتخاب‌های این صفحه' : 'انتخاب این صفحه';
      }
    }
  };
  form.addEventListener('change', update);
  clear?.addEventListener('click', () => {
    choices.forEach(input => { input.checked = false; });
    update();
    (choices.find(input => !input.closest('.collection-choice').hidden) || form.querySelector('[data-choice-search]'))?.focus();
  });
  const normalize = value => value.normalize('NFKC').replace(/[يى]/g, 'ی').replace(/ك/g, 'ک').replace(/[\s\u200c]+/g, ' ').trim().toLowerCase();
  for (const group of groups) {
    const tools = group.querySelector('.collection-choice-tools');
    if (!tools) continue;
    tools.hidden = false;
    group.querySelector('[data-select-group]').addEventListener('click', () => {
      const visible = [...group.querySelectorAll('.collection-choice:not([hidden]) input')];
      const all = visible.every(input => input.checked);
      visible.forEach(input => { input.checked = !all; });
      update();
    });
    group.querySelector('[data-choice-search]').addEventListener('input', event => {
      const term = normalize(event.target.value);
      const labels = [...group.querySelectorAll('.collection-choice')];
      labels.forEach(label => { label.hidden = !normalize(label.textContent).includes(term); });
      group.querySelector('.collection-no-match').hidden = labels.some(label => !label.hidden);
      update();
    });
  }
  update();
}
