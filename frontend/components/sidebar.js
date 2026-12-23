/** Role-aware responsive sidebar navigation component with grouped sections and aria-current. */
window.SC_SIDEBAR = {
  groups: {
    student: [
      {
        title: 'Overview',
        items: [
          { id: 'dashboard', label: 'Dashboard', href: 'dashboard.html', icon: 'bi-speedometer2' },
          { id: 'assistant', label: 'AI Assistant', href: 'assistant.html', icon: 'bi-stars' }
        ]
      },
      {
        title: 'Campus',
        items: [
          { id: 'notices', label: 'Notice Board', href: 'notices.html', icon: 'bi-megaphone' },
          { id: 'academics', label: 'Academics', href: 'academics.html', icon: 'bi-journal-bookmark' },
          { id: 'exams', label: 'Exam Schedule', href: 'exam-schedule.html', icon: 'bi-calendar-check' },
          { id: 'events', label: 'Campus Events', href: 'events.html', icon: 'bi-calendar-event' }
        ]
      },
      {
        title: 'Support & Account',
        items: [
          { id: 'complaints', label: 'My Complaints', href: 'complaints.html', icon: 'bi-chat-left-text' },
          { id: 'profile', label: 'My Profile', href: 'profile.html', icon: 'bi-person-circle' }
        ]
      }
    ],
    faculty: [
      {
        title: 'Overview',
        items: [
          { id: 'dashboard', label: 'Dashboard', href: 'dashboard.html', icon: 'bi-speedometer2' }
        ]
      },
      {
        title: 'Communication',
        items: [
          { id: 'notices', label: 'Notices', href: 'notices.html', icon: 'bi-megaphone' },
          { id: 'create-notice', label: 'Publish Notice', href: 'create-notice.html', icon: 'bi-plus-square' },
          { id: 'events', label: 'Campus Events', href: 'events.html', icon: 'bi-calendar-event' }
        ]
      },
      {
        title: 'Academic & Support',
        items: [
          { id: 'academics', label: 'Academics', href: 'academics.html', icon: 'bi-journal-bookmark' },
          { id: 'complaints', label: 'Assigned Complaints', href: 'complaints.html', icon: 'bi-clipboard-check' },
          { id: 'profile', label: 'My Profile', href: 'profile.html', icon: 'bi-person-circle' }
        ]
      }
    ],
    admin: [
      {
        title: 'Overview',
        items: [
          { id: 'dashboard', label: 'Dashboard', href: 'dashboard.html', icon: 'bi-speedometer2' }
        ]
      },
      {
        title: 'People & Academics',
        items: [
          { id: 'users', label: 'Users', href: 'users.html', icon: 'bi-people' },
          { id: 'departments', label: 'Departments', href: 'departments.html', icon: 'bi-building' },
          { id: 'courses', label: 'Courses', href: 'courses.html', icon: 'bi-book' },
          { id: 'timetables', label: 'Timetables', href: 'timetables.html', icon: 'bi-clock-history' },
          { id: 'academics', label: 'Academics', href: 'academics.html', icon: 'bi-journal-bookmark' },
          { id: 'exams', label: 'Exam Schedule', href: 'exam-schedule.html', icon: 'bi-calendar-check' }
        ]
      },
      {
        title: 'Campus Operations',
        items: [
          { id: 'notices', label: 'Notices', href: 'notices.html', icon: 'bi-megaphone' },
          { id: 'events', label: 'Events', href: 'events.html', icon: 'bi-calendar-event' },
          { id: 'complaints', label: 'Complaints', href: 'complaints.html', icon: 'bi-shield-exclamation' },
          { id: 'documents', label: 'Documents', href: 'documents.html', icon: 'bi-folder2-open' },
          { id: 'books', label: 'Library Books', href: 'books.html', icon: 'bi-journal-richtext' }
        ]
      },
      {
        title: 'AI & System',
        items: [
          { id: 'college-info', label: 'College Info', href: 'college-info.html', icon: 'bi-info-circle' },
          { id: 'sports-results', label: 'Sports Results', href: 'sports-results.html', icon: 'bi-trophy' },
          { id: 'settings', label: 'Settings', href: 'settings.html', icon: 'bi-gear' }
        ]
      }
    ]
  },

  render(role, activePage) {
    const slot = document.getElementById('sc-sidebar-slot');
    if (!slot) return;
    const prefix = SC_COMMON.rootPrefix();
    const groups = this.groups[role] || [];
    const roleLabel = role === 'admin' ? 'Admin Portal' : role === 'faculty' ? 'Faculty Portal' : 'Student Portal';

    const groupsHtml = groups.map((group) => `
      <div>
        <div class="sc-sidebar-group-title">${SC_COMMON.escapeHtml(group.title)}</div>
        <ul class="sc-sidebar-nav">
          ${group.items.map((item) => {
            const isActive = item.id === activePage;
            return `
              <li>
                <a href="${item.href}" class="${isActive ? 'active' : ''}"${isActive ? ' aria-current="page"' : ''}>
                  <i class="bi ${item.icon}" aria-hidden="true"></i>
                  <span>${SC_COMMON.escapeHtml(item.label)}</span>
                </a>
              </li>
            `;
          }).join('')}
        </ul>
      </div>
    `).join('');

    slot.innerHTML = `
      <div id="sc-sidebar-backdrop" class="sc-sidebar-backdrop" aria-hidden="true"></div>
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
            <i class="bi bi-x-lg" aria-hidden="true"></i>
          </button>
        </div>
        <nav class="sc-sidebar-nav-wrap" aria-label="${roleLabel} menu">
          ${groupsHtml}
        </nav>
        <div class="sc-sidebar-footer">
          <button type="button" id="sc-sidebar-logout" class="btn btn-outline-light btn-sm w-100 d-flex align-items-center justify-content-center gap-2 py-2">
            <i class="bi bi-box-arrow-right" aria-hidden="true"></i> Sign Out
          </button>
        </div>
      </aside>
    `;

    const logoutBtn = document.getElementById('sc-sidebar-logout');
    if (logoutBtn) logoutBtn.addEventListener('click', () => SC_AUTH.logout());
  }
};
