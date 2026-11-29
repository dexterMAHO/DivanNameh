// Animate only visible reading rows, and only while scrolling at reading-skipping speed.
const rows = [...document.querySelectorAll('.reading-sheet :is(.verse-row, .treasury-stanza)')];
if (rows.length) {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const visible = new Set();
  const active = new Set();
  const order = new Map(rows.map((row, index) => [row, index]));
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) visible.add(entry.target);
      else visible.delete(entry.target);
    }
  });
  for (const row of rows) {
    row.classList.add('poem-wave-row');
    observer.observe(row);
  }
  function clear(row) {
    row.classList.remove('is-scroll-wave');
    row.style.removeProperty('--wave-delay');
    row.style.removeProperty('--wave-distance');
    active.delete(row);
  }
  let lastY = window.scrollY;
  let lastTime = performance.now();
  let lastBurst = -Infinity;
  let frame = 0;
  let direction = 1;
  let speed = 0;
  function wave(now) {
    frame = 0;
    if (reduced.matches || document.hidden || now - lastBurst < 300) return;
    const candidates = [...visible].filter(row => {
      const bounds = row.getBoundingClientRect();
      return bounds.bottom > 0 && bounds.top < innerHeight && !active.has(row) && !row.matches(':focus-within');
    }).sort((a, b) => direction * (order.get(a) - order.get(b))).slice(0, 12);
    if (!candidates.length) return;
    lastBurst = now;
    const distance = Math.min(4, 1 + speed * .6) * direction;
    candidates.forEach((row, index) => {
      row.style.setProperty('--wave-delay', index * 55 + 'ms');
      row.style.setProperty('--wave-distance', distance + 'px');
      active.add(row);
      row.classList.add('is-scroll-wave');
    });
  }
  window.addEventListener('scroll', () => {
    const now = performance.now();
    const delta = window.scrollY - lastY;
    const velocity = Math.abs(delta) / Math.max(8, Math.min(120, now - lastTime));
    lastY = window.scrollY;
    lastTime = now;
    if (reduced.matches || Math.abs(delta) < 12 || velocity < .85) return;
    direction = delta > 0 ? 1 : -1;
    speed = velocity;
    if (!frame) frame = requestAnimationFrame(wave);
  }, {passive: true});
  document.addEventListener('animationend', event => {
    if (event.animationName === 'poem-row-wave' && active.has(event.target)) clear(event.target);
  });
  function stop() {
    cancelAnimationFrame(frame);
    frame = 0;
    for (const row of active) clear(row);
  }
  reduced.addEventListener('change', stop);
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
  window.addEventListener('pagehide', stop);
}
