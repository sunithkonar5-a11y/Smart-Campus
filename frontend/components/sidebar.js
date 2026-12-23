/** Role-aware responsive sidebar navigation component. */
window.SC_SIDEBAR = {
  links: {
    student: [
      { id: 'dashboard', label: 'Dashboard', href: 'dashboard.html', icon: 'bi-speedometer2' },
      { id: 'notices', label: 'Notice Board', href: 'notices.html', icon: 'bi-megaphone' },
      { id: 'academics', label: 'Academics', href: 'academics.html', icon: 'bi-journal-bookmark' },
      { id: 'exams', label: 'Exam Schedule', href: 'exam-schedule.html', icon: 'bi-calendar-check' },
      { id: 'events', label: 'Campus Events', href: 'events.html', icon: 'bi-calendar-event' },
      { id: 'complaints', label: 'My Complaints', href: 'complaints.html', icon: 'bi-chat-left-text' },
      { id: 'assistant', label: 'AI Assistant', href: 'assistant.html', icon: 'bi-stars' },
      { id: 'profile', label: 'My Profile', href: 'profile.html', icon: 'bi-person-circle' }
    ],
    faculty: [
      { id: 'dashboard', label: 'Dashboard', href: 'dashboard.html', icon: 'bi-speedometer2' },
      { id: 'notices', label: 'Notices', href: 'notices.html', icon: 'bi-megaphone' },
      { id: 'create-notice', label: 'Publish Notice', href: 'create-notice.html', icon: 'bi-plus-square' },
      { id: 'events', label: 'Campus Events', href: 'events.html', icon: 'bi-calendar-event' },
      { id: 'complaints', label: 'Assigned Complaints', href: 'complaints.html', icon: 'bi-clipboard-check' },
      { id: 'academics', label: 'Academics', href: 'academics.html', icon: 'bi-journal-bookmark' },
      { id: 'profile', label: 'My Profile', href: 'profile.html', icon: 'bi-person-circle' }
    ],
    admin: [
      { id: 'dashboard', label: 'Dashboard', href: 'dashboard.html', icon: 'bi-speedometer2' },
      { id: 'users', label: 'Users', href: 'users.html', icon: 'bi-people' },
      { id: 'notices', label: 'Notices', href: 'notices.html', icon: 'bi-megaphone' },
      { id: 'events', label: 'Events', href: 'events.html', icon: 'bi-calendar-event' },
      { id: 'academics', label: 'Academics', href: 'academics.html', icon: 'bi-journal-bookmark' },
      { id: 'exams', label: 'Exam Schedule', href: 'exam-schedule.html', icon: 'bi-calendar-check' },
      { id: 'documents', label: 'Documents', href: 'documents.html', icon: 'bi-folder2-open' },
      { id: 'complaints', label: 'Complaints', href: 'complaints.html', icon: 'bi-shield-exclamation' },
      { id: 'departments', label: 'Departments', href: 'departments.html', icon: 'bi-building' },
      { id: 'courses', label: 'Courses', href: 'courses.html', icon: 'bi-book' },
      { id: 'timetables', label: 'Timetables', href: 'timetables.html', icon: 'bi-clock-history' },
      { id: 'books', label: 'Library Books', href: 'books.html', icon: 'bi-journal-richtext' },
      { id: 'college-info', label: 'College Info', href: 'college-info.html', icon: 'bi-info-circle' },
      { id: 'sports-results', label: 'Sports Results', href: 'sports-results.html', icon: 'bi-trophy' },
      { id: 'settings', label: 'Settings', href: 'settings.html', icon: 'bi-gear' }
    ]
  },

  render(role, activePage) {
    const slot = document.getElementById('sc-sidebar-slot');
    if (!slot) return;
    const prefix = SC_COMMON.rootPrefix();
    const items = this.links[role] || [];
    const roleLabel = role === 'admin' ? 'Admin Portal' : role === 'faculty' ? 'Faculty Portal' : 'Student Portal';

    slot.innerHTML = `
      <div id="sc-sidebar-backdrop" class="sc-sidebar-backdrop"></div>
      <aside id="sc-sidebar" class="sc-sidebar" aria-label="Primary navigation">
        <div class="sc-sidebar-brand">
          <a href="dashboard.html" class="sc-link-brand">
            <img src="${prefix}assets/images/logo.svg" alt="SmartCampus">
            <div>
              <div class="lh-1">SmartCampus</div>
              <span class="sc-sidebar-role">${roleLabel}</span>
            </div>
          </a>
          <button type="button" id="sc-sidebar-close" class="sc-sidebar-close" aria-label="Close navigation menu">
            <i class="bi bi-x-lg"></i>
          </button>
        </div>
        <nav class="flex-grow-1">
          <ul class="sc-sidebar-nav">
            ${items.map((item) => `
              <li>
                <a href="${item.href}" class="${item.id === activePage ? 'active' : ''}">
                  <i class="bi ${item.icon}"></i>
                  <span>${SC_COMMON.escapeHtml(item.label)}</span>
                </a>
              </li>
            `).join('')}
          </ul>
        </nav>
        <div class="sc-sidebar-footer">
          <button type="button" id="sc-sidebar-logout" class="btn btn-outline-light btn-sm w-100 d-flex align-items-center justify-content-center gap-2">
            <i class="bi bi-box-arrow-right"></i> Sign Out
          </button>
        </div>
      </aside>
    `;

    const logoutBtn = document.getElementById('sc-sidebar-logout');
    if (logoutBtn) logoutBtn.addEventListener('click', () => SC_AUTH.logout());
  }
};
