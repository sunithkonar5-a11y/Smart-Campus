/** Faculty Events view controller. */
(async () => {
  const user = await SC_NAV.initAppPage({ role: 'faculty', activePage: 'events', pageTitle: 'Campus Events' });
  if (!user) return;

  const grid = document.getElementById('faculty-events-grid');
  const loadEvents = async () => {
    grid.innerHTML = `<div class="col-12">${SC_COMMON.loadingState('Loading events...')}</div>`;
    try {
      const data = await SC_API.get('/events?scope=all&limit=50');
      if (!data.items.length) {
        grid.innerHTML = `<div class="col-12">${SC_COMMON.emptyState('bi-calendar-event', 'No events scheduled')}</div>`;
        return;
      }
      grid.innerHTML = data.items.map((e) => `
        <div class="col-12 col-md-6 col-lg-4">
          <div class="sc-card h-100">
            <div class="sc-card-body">
              <div class="d-flex justify-content-between align-items-center mb-2">
                <span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(e.category)}</span>
                <span class="sc-badge ${e.is_upcoming ? 'sc-badge-success' : 'sc-badge-neutral'}">${e.is_upcoming ? 'Upcoming' : 'Past'}</span>
              </div>
              <h3 class="h6 fw-bold mb-2 sc-break-words">${SC_COMMON.escapeHtml(e.title)}</h3>
              <p class="small text-secondary sc-break-words">${SC_COMMON.escapeHtml(e.description)}</p>
              <div class="small text-muted">
                <div><i class="bi bi-calendar3 me-1"></i>${SC_COMMON.formatDate(e.event_date, true)}</div>
                <div><i class="bi bi-geo-alt me-1"></i>${SC_COMMON.escapeHtml(e.venue)}</div>
              </div>
            </div>
          </div>
        </div>`).join('');
    } catch (err) {
      grid.innerHTML = `<div class="col-12">${SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load events', err.message)}</div>`;
    }
  };
  await loadEvents();
})();
