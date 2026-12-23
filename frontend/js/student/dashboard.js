/** Student dashboard loader (real backend stats, notices, events, exams, complaints). */
(async () => {
  const user = await SC_NAV.initAppPage({ role: 'student', activePage: 'dashboard', pageTitle: 'Student Dashboard' });
  if (!user) return;

  document.getElementById('welcome-name').textContent = user.full_name;
  document.getElementById('welcome-meta').textContent =
    `${user.department_name || 'JIS College of Engineering'}${user.semester ? ` • Semester ${user.semester}` : ''}${user.roll_number ? ` • ${user.roll_number}` : ''}`;

  try {
    const [stats, notices, events, exams, complaints] = await Promise.all([
      SC_API.get('/dashboard/stats'),
      SC_API.get('/notices?limit=4'),
      SC_API.get('/events?scope=upcoming&limit=3'),
      SC_API.get('/academics?category=Examination+Schedule&limit=4'),
      SC_API.get('/complaints?limit=4')
    ]);

    document.getElementById('stat-notices').textContent = stats.total_notices;
    document.getElementById('stat-events').textContent = stats.upcoming_events;
    document.getElementById('stat-open-complaints').textContent = stats.open_complaints;
    document.getElementById('stat-resolved-complaints').textContent = stats.resolved_complaints;

    const noticeBox = document.getElementById('dash-notices');
    noticeBox.innerHTML = notices.items.length
      ? notices.items.map((n) => `
          <a href="notice-details.html?id=${n.id}" class="sc-notice-item ${n.is_important ? 'important' : ''}">
            <div class="d-flex justify-content-between align-items-start gap-2 mb-1">
              <strong class="small sc-break-words">${SC_COMMON.escapeHtml(n.title)}</strong>
              ${n.is_important ? '<span class="sc-badge sc-badge-danger">Important</span>' : ''}
            </div>
            <div class="text-muted" style="font-size:0.78rem;">
              ${SC_COMMON.escapeHtml(n.category)} &bull; ${SC_COMMON.formatDate(n.published_at)}
            </div>
          </a>`).join('')
      : SC_COMMON.emptyState('bi-megaphone', 'No notices available');

    const eventBox = document.getElementById('dash-events');
    eventBox.innerHTML = events.items.length
      ? events.items.map((e) => `
          <a href="event-details.html?id=${e.id}" class="d-block p-3 border-bottom text-decoration-none text-dark">
            <div class="d-flex justify-content-between align-items-start gap-2">
              <strong class="small sc-break-words">${SC_COMMON.escapeHtml(e.title)}</strong>
              <span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(e.category)}</span>
            </div>
            <div class="text-muted mt-1" style="font-size:0.78rem;">
              <i class="bi bi-calendar3 me-1"></i>${SC_COMMON.formatDate(e.event_date, true)} &bull;
              <i class="bi bi-geo-alt me-1"></i>${SC_COMMON.escapeHtml(e.venue)}
            </div>
          </a>`).join('')
      : SC_COMMON.emptyState('bi-calendar-event', 'No upcoming events');

    const examBox = document.getElementById('dash-exams');
    examBox.innerHTML = exams.items.length
      ? exams.items.map((r) => `
          <div class="d-flex justify-content-between align-items-start gap-2 p-3 border-bottom">
            <div class="sc-min-w-0">
              <div class="fw-semibold small sc-break-words">${SC_COMMON.escapeHtml(r.title)}</div>
              <div class="text-muted" style="font-size:0.76rem;">
                ${SC_COMMON.escapeHtml(r.subject_code || '')} ${r.time_slot ? `&bull; ${SC_COMMON.escapeHtml(r.time_slot)}` : ''}
              </div>
            </div>
            <span class="sc-badge sc-badge-warning">${SC_COMMON.formatDate(r.event_date)}</span>
          </div>`).join('')
      : SC_COMMON.emptyState('bi-calendar-check', 'No exam schedules posted');

    const compBox = document.getElementById('dash-complaints');
    compBox.innerHTML = complaints.items.length
      ? complaints.items.map((c) => `
          <a href="complaint-details.html?id=${c.id}" class="d-flex justify-content-between align-items-center gap-2 p-3 border-bottom text-decoration-none text-dark">
            <div class="sc-min-w-0">
              <div class="fw-semibold small text-truncate">${SC_COMMON.escapeHtml(c.title)}</div>
              <div class="text-muted" style="font-size:0.76rem;">${SC_COMMON.escapeHtml(c.ticket_number)} &bull; ${SC_COMMON.escapeHtml(c.category)}</div>
            </div>
            ${SC_COMMON.statusBadge(c.status)}
          </a>`).join('')
      : SC_COMMON.emptyState('bi-chat-left-text', 'No complaints submitted', 'Submit an issue whenever you need campus support.', '<a href="submit-complaint.html" class="btn btn-sm btn-sc-primary">Submit Complaint</a>');
  } catch (err) {
    SC_COMMON.toast(err.message, 'error');
  }
})();
