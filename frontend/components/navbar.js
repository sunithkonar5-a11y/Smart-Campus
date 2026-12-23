/** Topbar component for authenticated dashboard pages. */
window.SC_NAVBAR = {
  render(user, pageTitle) {
    const slot = document.getElementById('sc-navbar-slot');
    if (!slot) return;
    const profileHref = user.role === 'admin' ? 'settings.html' : 'profile.html';

    slot.innerHTML = `
      <header class="sc-topbar">
        <div class="sc-topbar-left">
          <button type="button" id="sc-menu-toggle" class="sc-menu-toggle" aria-label="Open navigation menu">
            <i class="bi bi-list"></i>
          </button>
          <h1 class="sc-page-heading">${SC_COMMON.escapeHtml(pageTitle)}</h1>
        </div>
        <div class="sc-topbar-right">
          <button type="button" id="sc-notif-btn" class="sc-icon-btn" aria-label="Notifications">
            <i class="bi bi-bell"></i>
            <span id="sc-notif-count" class="sc-notif-dot d-none">0</span>
          </button>
          <a href="${profileHref}" class="sc-user-chip text-decoration-none" title="${SC_COMMON.escapeHtml(user.email)}">
            <span class="sc-avatar">${SC_COMMON.initials(user.full_name)}</span>
            <span class="sc-user-name-label">${SC_COMMON.escapeHtml(user.full_name.split(' ')[0])}</span>
          </a>
        </div>
      </header>
    `;

    const notifBtn = document.getElementById('sc-notif-btn');
    if (notifBtn) {
      notifBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const panel = document.getElementById('sc-notif-panel');
        if (panel) panel.classList.toggle('show');
      });
    }
  }
};
