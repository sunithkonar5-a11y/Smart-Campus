/** Mobile-only bottom navigation bar (<= 5 items, opens grouped drawer on More). */
window.SC_BOTTOM_NAV = {
  itemsByRole: {
    student: [
      { id: 'dashboard', label: 'Home', href: 'dashboard.html', icon: 'bi-speedometer2' },
      { id: 'notices', label: 'Notices', href: 'notices.html', icon: 'bi-megaphone' },
      { id: 'assistant', label: 'Ask AI', href: 'assistant.html', icon: 'bi-stars' },
      { id: 'complaints', label: 'Issues', href: 'complaints.html', icon: 'bi-chat-left-text' }
    ],
    faculty: [
      { id: 'dashboard', label: 'Home', href: 'dashboard.html', icon: 'bi-speedometer2' },
      { id: 'notices', label: 'Notices', href: 'notices.html', icon: 'bi-megaphone' },
      { id: 'create-notice', label: 'Publish', href: 'create-notice.html', icon: 'bi-plus-square' },
      { id: 'complaints', label: 'Issues', href: 'complaints.html', icon: 'bi-clipboard-check' }
    ],
    admin: [
      { id: 'dashboard', label: 'Home', href: 'dashboard.html', icon: 'bi-speedometer2' },
      { id: 'users', label: 'Users', href: 'users.html', icon: 'bi-people' },
      { id: 'notices', label: 'Notices', href: 'notices.html', icon: 'bi-megaphone' },
      { id: 'complaints', label: 'Issues', href: 'complaints.html', icon: 'bi-shield-exclamation' }
    ]
  },

  render(role, activePage) {
    if (document.getElementById('sc-bottom-nav')) return;
    const shell = document.querySelector('.sc-app-shell');
    if (!shell) return;
    const items = this.itemsByRole[role] || [];
    if (!items.length) return;

    const nav = document.createElement('nav');
    nav.id = 'sc-bottom-nav';
    nav.className = 'sc-bottom-nav';
    nav.setAttribute('aria-label', 'Mobile quick navigation');

    const linksHtml = items.map((item) => {
      const isActive = item.id === activePage;
      return `
        <a href="${item.href}" class="sc-bottom-nav-item${isActive ? ' active' : ''}"${isActive ? ' aria-current="page"' : ''}>
          <i class="bi ${item.icon}" aria-hidden="true"></i>
          <span>${SC_COMMON.escapeHtml(item.label)}</span>
        </a>
      `;
    }).join('');

    nav.innerHTML = `${linksHtml}
      <button type="button" id="sc-bottom-more-btn" class="sc-bottom-nav-item" aria-label="Open full navigation menu" aria-controls="sc-sidebar" aria-expanded="false">
        <i class="bi bi-grid" aria-hidden="true"></i>
        <span>More</span>
      </button>
    `;

    shell.appendChild(nav);
  }
};
