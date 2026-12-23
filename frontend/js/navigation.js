/** Page shell bootstrapper connecting sidebar, navbar, notification drawer, and footer. */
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
    const closeBtn = document.getElementById('sc-sidebar-close');
    if (!sidebar || !backdrop) return;

    const close = () => {
      sidebar.classList.remove('open');
      backdrop.classList.remove('show');
    };
    const open = () => {
      sidebar.classList.add('open');
      backdrop.classList.add('show');
    };

    if (openBtn) openBtn.addEventListener('click', open);
    if (closeBtn) closeBtn.addEventListener('click', close);
    backdrop.addEventListener('click', close);
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        close();
        const panel = document.getElementById('sc-notif-panel');
        if (panel) panel.classList.remove('show');
      }
    });
  }
};
