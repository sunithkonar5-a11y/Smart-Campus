/** Admin Dashboard controller with token-driven Chart.js visualizations and accessible summaries. */
(async () => {
  const user = await SC_NAV.initAppPage({ role: 'admin', activePage: 'dashboard', pageTitle: 'Admin Dashboard' });
  if (!user) return;

  const rootStyles = getComputedStyle(document.documentElement);
  const token = (name, fallback) => rootStyles.getPropertyValue(name).trim() || fallback;
  const chartFont = { family: "'Plus Jakarta Sans', 'Inter', system-ui, sans-serif", size: 12 };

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
            <span class="sc-activity-dot" aria-hidden="true"></span>
            <div class="sc-min-w-0">
              <div class="small fw-semibold sc-break-words">${SC_COMMON.escapeHtml(a.title)}</div>
              <div class="sc-meta-text">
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
              <div class="sc-meta-text">${SC_COMMON.escapeHtml(n.category)} &bull; ${SC_COMMON.formatDate(n.published_at)}</div>
            </div>
            ${n.is_important ? '<span class="sc-badge sc-badge-danger">Important</span>' : ''}
          </div>`).join('')
      : SC_COMMON.emptyState('bi-megaphone', 'No notices yet');

    // Render token-driven accessible Chart.js visualizations
    if (window.Chart) {
      const palette = [
        token('--sc-chart-3', '#d97706'),
        token('--sc-chart-2', '#0e7490'),
        token('--sc-chart-4', '#2563eb'),
        token('--sc-chart-1', '#1e3a5f'),
        token('--sc-chart-5', '#059669'),
        token('--sc-chart-6', '#dc2626')
      ];
      const gridColor = token('--sc-chart-grid', '#dde5ef');
      const mutedText = token('--sc-text-muted', '#475569');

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
              backgroundColor: token('--sc-chart-1', '#2563eb'),
              borderRadius: 6,
              maxBarThickness: 42
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
              legend: { display: false },
              tooltip: { titleFont: chartFont, bodyFont: chartFont }
            },
            scales: {
              x: { grid: { display: false }, ticks: { color: mutedText, font: chartFont } },
              y: { beginAtZero: true, grid: { color: gridColor }, ticks: { color: mutedText, precision: 0, font: chartFont } }
            }
          }
        });
      }

      const stLabels = Object.keys(stats.complaints_by_status || {});
      const stValues = Object.values(stats.complaints_by_status || {});
      const ctx2 = document.getElementById('complaintsStatusChart');
      const summaryEl = document.getElementById('complaints-status-summary');
      if (ctx2 && stLabels.length) {
        new Chart(ctx2, {
          type: 'doughnut',
          data: {
            labels: stLabels,
            datasets: [{
              data: stValues,
              backgroundColor: palette.slice(0, stLabels.length),
              borderColor: token('--sc-surface', '#ffffff'),
              borderWidth: 2
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '62%',
            plugins: {
              legend: { display: false },
              tooltip: { titleFont: chartFont, bodyFont: chartFont }
            }
          }
        });

        if (summaryEl) {
          summaryEl.innerHTML = stLabels.map((label, idx) => `
            <div class="sc-chart-legend-item">
              <span class="d-inline-flex align-items-center gap-2 sc-min-w-0">
                <span class="sc-chart-swatch" style="background:${palette[idx % palette.length]};" aria-hidden="true"></span>
                <span class="text-truncate">${SC_COMMON.escapeHtml(label)}</span>
              </span>
              <strong class="sc-tabular text-dark">${SC_COMMON.escapeHtml(stValues[idx])}</strong>
            </div>
          `).join('');
        }
      } else if (summaryEl) {
        summaryEl.classList.add('d-none');
      }
    }
  } catch (err) {
    SC_COMMON.toast(err.message, 'error');
  }
})();
