/** Admin Dashboard controller with live Chart.js visualizations and activity feed. */
(async () => {
  const user = await SC_NAV.initAppPage({ role: 'admin', activePage: 'dashboard', pageTitle: 'Admin Dashboard' });
  if (!user) return;

  try {
    const [stats, activity, notices] = await Promise.all([
      SC_API.get('/dashboard/stats'),
      SC_API.get('/activity/recent'),
      SC_API.get('/notices?limit=5')
    ]);

    document.getElementById('stat-students').textContent = stats.total_students;
    document.getElementById('stat-faculty').textContent = stats.total_faculty;
    document.getElementById('stat-notices').textContent = stats.total_notices;
    document.getElementById('stat-events').textContent = stats.upcoming_events;
    document.getElementById('stat-complaints').textContent = stats.total_complaints;
    document.getElementById('stat-pending').textContent = stats.pending_complaints;

    const actBox = document.getElementById('recent-activity');
    actBox.innerHTML = activity.length
      ? activity.map((a) => `
          <div class="sc-activity-item">
            <span class="sc-activity-dot"></span>
            <div class="sc-min-w-0">
              <div class="small fw-semibold sc-break-words">${SC_COMMON.escapeHtml(a.title)}</div>
              <div class="text-muted" style="font-size:0.75rem;">
                ${SC_COMMON.escapeHtml(a.type)} &bull; ${SC_COMMON.escapeHtml(a.meta)} &bull; ${SC_COMMON.formatDate(a.timestamp, true)}
              </div>
            </div>
          </div>`).join('')
      : SC_COMMON.emptyState('bi-activity', 'No recent activity');

    document.getElementById('admin-recent-notices').innerHTML = notices.items.length
      ? notices.items.map((n) => `
          <div class="p-3 border-bottom d-flex justify-content-between align-items-start gap-2">
            <div class="sc-min-w-0">
              <div class="small fw-semibold sc-break-words">${SC_COMMON.escapeHtml(n.title)}</div>
              <div class="text-muted" style="font-size:0.75rem;">${SC_COMMON.escapeHtml(n.category)} &bull; ${SC_COMMON.formatDate(n.published_at)}</div>
            </div>
            ${n.is_important ? '<span class="sc-badge sc-badge-danger">Important</span>' : ''}
          </div>`).join('')
      : SC_COMMON.emptyState('bi-megaphone', 'No notices yet');

    // Render Chart.js charts if loaded
    if (window.Chart) {
      const catLabels = Object.keys(stats.complaints_by_category || {});
      const catValues = Object.values(stats.complaints_by_category || {});
      const ctx1 = document.getElementById('complaintsCategoryChart');
      if (ctx1 && catLabels.length) {
        new Chart(ctx1, {
          type: 'bar',
          data: {
            labels: catLabels,
            datasets: [{
              label: 'Complaints',
              data: catValues,
              backgroundColor: '#2563eb',
              borderRadius: 6
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true, ticks: { precision: 0 } } }
          }
        });
      }

      const stLabels = Object.keys(stats.complaints_by_status || {});
      const stValues = Object.values(stats.complaints_by_status || {});
      const ctx2 = document.getElementById('complaintsStatusChart');
      if (ctx2 && stLabels.length) {
        new Chart(ctx2, {
          type: 'doughnut',
          data: {
            labels: stLabels,
            datasets: [{
              data: stValues,
              backgroundColor: ['#f59e0b', '#0ea5e9', '#6366f1', '#2563eb', '#10b981', '#ef4444']
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { position: 'bottom' } }
          }
        });
      }
    }
  } catch (err) {
    SC_COMMON.toast(err.message, 'error');
  }
})();
