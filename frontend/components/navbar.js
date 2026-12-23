/** Topbar component for authenticated dashboard pages with accessible skip link and role context. */
window.SC_NAVBAR = {
  render(user, pageTitle) {
    const slot = document.getElementById('sc-navbar-slot');
    if (!slot) return;
    const profileHref = user.role === 'admin' ? 'settings.html' : 'profile.html';
    const roleName = user.role === 'admin' ? 'Administrator' : user.role === 'faculty' ? 'Faculty' : 'Student';

    slot.innerHTML = `
      <a href="#sc-main-content" class="sc-skip-link">Skip to main content</a>
      <header class="sc-topbar">
        <div class="sc-topbar-left">
          <button type="button" id="sc-menu-toggle" class="sc-menu-toggle" aria-label="Open navigation menu" aria-controls="sc-sidebar" aria-expanded="false">
            <i class="bi bi-list" aria-hidden="true"></i>
          </button>
          <div class="sc-page-heading-wrap">
            <h1 class="sc-page-heading">${SC_COMMON.escapeHtml(pageTitle)}</h1>
            <div class="sc-page-subtitle">JIS College of Engineering &bull; ${roleName}</div>
          </div>
        </div>
        <div class="sc-topbar-right">
          <button type="button" id="sc-notif-btn" class="sc-icon-btn" aria-label="Toggle notifications" aria-controls="sc-notif-panel" aria-expanded="false">
            <i class="bi bi-bell" aria-hidden="true"></i>
            <span id="sc-notif-count" class="sc-notif-dot d-none">0</span>
          </button>
          <a href="${profileHref}" class="sc-user-chip text-decoration-none" title="${SC_COMMON.escapeHtml(user.email)}" aria-label="Account profile for ${SC_COMMON.escapeHtml(user.full_name)}">
            <span class="sc-avatar" aria-hidden="true">${SC_COMMON.initials(user.full_name)}</span>
            <span class="sc-user-name-label">${SC_COMMON.escapeHtml(user.full_name.split(' ')[0])}</span>
          </a>
        </div>
      </header>
    `;

    const mainEl = document.querySelector('main.sc-content');
    if (mainEl && !mainEl.id) {
      mainEl.id = 'sc-main-content';
      mainEl.setAttribute('tabindex', '-1');
    }

    const notifBtn = document.getElementById('sc-notif-btn');
    if (notifBtn) {
      notifBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const panel = document.getElementById('sc-notif-panel');
        if (!panel) return;
        const isOpen = panel.classList.toggle('show');
        notifBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      });
    }
  }
};
