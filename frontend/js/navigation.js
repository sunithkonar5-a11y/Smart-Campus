/** Page shell bootstrapper connecting sidebar, navbar, mobile bottom nav, notifications, and focus management. */
window.SC_NAV = {
  async initAppPage({ role, activePage, pageTitle }) {
    const user = await SC_AUTH.requireAuth(role ? [role] : []);
    if (!user) return null;

    document.title = `${pageTitle} | SmartCampus`;

    if (window.SC_SIDEBAR) {
      SC_SIDEBAR.render(user.role, activePage);
    }
    if (window.SC_NAVBAR) {
      SC_NAVBAR.render(user, pageTitle);
    }
    if (window.SC_BOTTOM_NAV) {
      SC_BOTTOM_NAV.render(user.role, activePage);
    }
    if (window.SC_NOTIF_PANEL) {
      SC_NOTIF_PANEL.render();
    }
    if (window.SC_FOOTER) {
      SC_FOOTER.renderAppFooter();
    }

    this.bindMobileMenu();
    await SC_NOTIFICATIONS.refreshBadge();
    return user;
  },

  bindMobileMenu() {
    const sidebar = document.getElementById('sc-sidebar');
    const backdrop = document.getElementById('sc-sidebar-backdrop');
    const openBtn = document.getElementById('sc-menu-toggle');
    const moreBtn = document.getElementById('sc-bottom-more-btn');
    const closeBtn = document.getElementById('sc-sidebar-close');
    const notifBtn = document.getElementById('sc-notif-btn');
    if (!sidebar || !backdrop) return;

    let lastTrigger = openBtn || moreBtn || null;

    const setExpanded = (state) => {
      const val = state ? 'true' : 'false';
      if (openBtn) openBtn.setAttribute('aria-expanded', val);
      if (moreBtn) moreBtn.setAttribute('aria-expanded', val);
    };

    const close = (restoreFocus) => {
      const wasOpen = sidebar.classList.contains('open');
      sidebar.classList.remove('open');
      backdrop.classList.remove('show');
      setExpanded(false);
      if (wasOpen && restoreFocus && lastTrigger) {
        lastTrigger.focus();
      }
    };

    const open = (triggerEl) => {
      lastTrigger = triggerEl || openBtn || moreBtn;
      sidebar.classList.add('open');
      backdrop.classList.add('show');
      setExpanded(true);
      if (closeBtn) closeBtn.focus();
    };

    if (openBtn) openBtn.addEventListener('click', () => open(openBtn));
    if (moreBtn) moreBtn.addEventListener('click', () => open(moreBtn));
    if (closeBtn) closeBtn.addEventListener('click', () => close(true));
    backdrop.addEventListener('click', () => close(true));

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        close(true);
        const panel = document.getElementById('sc-notif-panel');
        if (panel && panel.classList.contains('show')) {
          panel.classList.remove('show');
          if (notifBtn) {
            notifBtn.setAttribute('aria-expanded', 'false');
            notifBtn.focus();
          }
        }
      }
    });
  }
};
