const sidebar = document.getElementById('sidebar');
const content = document.getElementById('content');
const topbar = document.getElementById('topbar');
const toggleBtn = document.getElementById('toggleBtn');
const mobileBtn = document.getElementById('mobileBtn');
const overlay = document.getElementById('overlay');

function syncTopbarOffset() {
  if (!topbar || !content) {
    return;
  }

  const topbarHeight = topbar.classList.contains('d-none') ? 0 : Math.ceil(topbar.getBoundingClientRect().height);
  document.documentElement.style.setProperty('--topbar-offset', `${topbarHeight}px`);
}

syncTopbarOffset();
window.addEventListener('load', syncTopbarOffset);
window.addEventListener('resize', syncTopbarOffset);

if (toggleBtn) {
  toggleBtn.addEventListener('click', () => {
    sidebar?.classList.toggle('collapsed');
    content?.classList.toggle('full');
    topbar?.classList.toggle('full');
    syncTopbarOffset();
  });
}

if (mobileBtn) {
  mobileBtn.addEventListener('click', () => {
    sidebar?.classList.add('mobile-show');
    overlay?.classList.add('show');
    syncTopbarOffset();
  });
}

if (overlay) {
  overlay.addEventListener('click', () => {
    sidebar?.classList.remove('mobile-show');
    overlay.classList.remove('show');
    syncTopbarOffset();
  });
}
