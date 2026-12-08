// Public site: mobile menu + animated skill bars (no editing code lives here any more)
document.querySelector('.burger')?.addEventListener('click', () =>
  document.querySelector('.menu').classList.toggle('open'));

requestAnimationFrame(() => requestAnimationFrame(() =>
  document.querySelectorAll('.fill').forEach(b => { b.style.width = b.dataset.level + '%'; })));
