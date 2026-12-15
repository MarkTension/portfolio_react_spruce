// Home page only: topic filter, hover previews and the swelling links.

// --- topic filter: several topics can be on at once (a post needs just one of them)
const active = new Set();
const tagButtons = [...document.querySelectorAll('[data-tag]')];
const allButton = document.querySelector('[data-all]');
const rows = [...document.querySelectorAll('.post-row')];

function applyFilter() {
  tagButtons.forEach((b) => b.classList.toggle('active', active.has(b.dataset.tag)));
  allButton.classList.toggle('active', active.size === 0);
  rows.forEach((row) => {
    const tags = row.dataset.tags.split(' ');
    row.hidden = active.size > 0 && !tags.some((t) => active.has(t));
  });
  document.querySelectorAll('.year').forEach((year) => {
    year.hidden = !year.querySelector('.post-row:not([hidden])');
  });
}
tagButtons.forEach((b) =>
  b.addEventListener('click', () => {
    active.has(b.dataset.tag) ? active.delete(b.dataset.tag) : active.add(b.dataset.tag);
    applyFilter();
  }),
);
allButton.addEventListener('click', () => {
  active.clear();
  applyFilter();
});

// --- hovering a post shows its video or image at the right edge of the window
const preview = document.createElement('div');
preview.className = 'preview';
document.body.append(preview);
rows.forEach((row) => {
  const { video, img } = row.dataset;
  if (!video && !img) return;
  row.addEventListener('mouseenter', () => {
    preview.innerHTML = video
      ? `<video src="${video}" autoplay muted loop playsinline></video>`
      : `<img src="${img}" alt="">`;
  });
  row.addEventListener('mouseleave', () => (preview.innerHTML = ''));
});

// --- Mac-dock style magnification: each link swells, and warms from red to the
// "Mark Tensen" orange, the closer the cursor is to its center
const nav = document.querySelector('.links');
const links = [...nav.querySelectorAll('a')];
const mix = (from, to, t) => Math.round(from + (to - from) * t);
function magnify(x, y) {
  const sigma = 30; // falloff radius in px
  links.forEach((a) => {
    const r = a.getBoundingClientRect();
    const dx = x - (r.left + r.width / 2);
    const dy = y - (r.top + r.height / 2);
    const t = x === null ? 0 : Math.exp(-(dx * dx + dy * dy) / (2 * sigma * sigma));
    a.style.transform = `scale(${1 + 0.3 * t})`;
    a.style.color = `rgb(${mix(214, 255, t)}, ${mix(54, 165, t)}, ${mix(54, 0, t)})`;
    a.style.zIndex = Math.round(100 + t * 100);
  });
}
nav.addEventListener('mousemove', (e) => {
  if (matchMedia('(max-width: 768px)').matches) return;
  magnify(e.clientX, e.clientY);
});
nav.addEventListener('mouseleave', () => magnify(null, null));

// --- iOS Safari sometimes ignores the autoplay attribute
document.querySelectorAll('.videos video').forEach((v) => v.play().catch(() => {}));
