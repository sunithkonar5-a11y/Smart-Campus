/** Faculty Dashboard controller. */
(async () => {
  const user = await SC_NAV.initAppPage({ role: 'faculty', activePage: 'dashboard', pageTitle: 'Faculty Dashboard' });
  if (!user) return;

  document.getElementById('welcome-name').textContent = user.full_name;
  document.getElementById('welcome-meta').textContent = `${user.designation || 'Faculty Member'} • ${user.department_name || 'JIS College of Engineering'}`;

  try {
    const [stats, notices, events, complaints] = await Promise.all([
      SC_API.get('/dashboard/stats'),
      SC_API.get('/notices?limit=4'),
      SC_API.get('/events?scope=upcoming&limit=3'),
      SC_API.get('/complaints?limit=5')
    ]);

    document.getElementById('stat-published').textContent = stats.published_notices;
    document.getElementById('stat-assigned').textContent = stats.assigned_complaints;
    document.getElementById('stat-pending').textContent = stats.pending_complaints;
    document.getElementById('stat-events').textContent = stats.upcoming_events;

    document.getElementById('fac-notices').innerHTML = notices.items.length
      ? notices.items.map((n) => `
          <div class="p-3 border-bottom d-flex justify-content-between align-items-start gap-2">
            <div class="sc-min-w-0">
              <div class="fw-semibold small sc-break-words">${SC_COMMON.escapeHtml(n.title)}</div>
              <div class="text-muted" style="font-size:0.76rem;">${SC_COMMON.escapeHtml(n.category)} &bull; ${SC_COMMON.formatDate(n.published_at)}</div>
            </div>
            ${n.is_important ? '<span class="sc-badge sc-badge-danger">Important</span>' : ''}
          </div>`).join('')
      : SC_COMMON.emptyState('bi-megaphone', 'No notices yet');

    document.getElementById('fac-complaints').innerHTML = complaints.items.length
      ? complaints.items.map((c) => `
          <a href="complaint-details.html?id=${c.id}" class="d-flex justify-content-between align-items-center gap-2 p-3 border-bottom text-decoration-none text-dark">
            <div class="sc-min-w-0">
              <div class="fw-semibold small text-truncate">${SC_COMMON.escapeHtml(c.title)}</div>
              <div class="text-muted" style="font-size:0.76rem;">${SC_COMMON.escapeHtml(c.ticket_number)} &bull; ${SC_COMMON.escapeHtml(c.category)}</div>
            </div>
            ${SC_COMMON.statusBadge(c.status)}
          </a>`).join('')
      : SC_COMMON.emptyState('bi-clipboard-check', 'No assigned complaints');

    document.getElementById('fac-events').innerHTML = events.items.length
      ? events.items.map((e) => `
          <div class="p-3 border-bottom">
            <div class="fw-semibold small sc-break-words">${SC_COMMON.escapeHtml(e.title)}</div>
            <div class="text-muted" style="font-size:0.76rem;">${SC_COMMON.formatDate(e.event_date, true)} &bull; ${SC_COMMON.escapeHtml(e.venue)}</div>
          </div>`).join('')
      : SC_COMMON.emptyState('bi-calendar-event', 'No upcoming events');
  } catch (err) {
    SC_COMMON.toast(err.message, 'error');
  }
})();
