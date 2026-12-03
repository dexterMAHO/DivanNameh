const picker = document.querySelector('.house-topic-picker');
if (picker) {
  const inputs = [...picker.querySelectorAll('input[name=topic]')];
  const count = picker.querySelector('[data-topic-count]');
  const clear = picker.querySelector('[data-topic-clear]');
  const update = () => {
    const selected = inputs.filter(input => input.checked).length;
    count.textContent = selected ? selected.toLocaleString('fa-IR') + ' موضوع انتخاب‌شده' : 'همهٔ موضوع‌ها';
    clear.hidden = !selected;
  };
  picker.addEventListener('change', update);
  clear.addEventListener('click', () => {
    inputs.forEach(input => { input.checked = false; });
    update();
    inputs[0]?.focus();
  });
  update();
}
