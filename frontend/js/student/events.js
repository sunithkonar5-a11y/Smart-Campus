/** Student Events list and Event Details controller. */
(async () => {
  const isDetail = window.location.pathname.endsWith('event-details.html');
  const user = await SC_NAV.initAppPage({
    role: 'student',
    activePage: 'events',
    pageTitle: isDetail ? 'Event Details' : 'Campus Events'
  });
  if (!user) return;

  if (isDetail) {
    const id = SC_COMMON.getParam('id');
    const container = document.getElementById('event-detail-container');
    if (!id) {
      container.innerHTML = SC_COMMON.emptyState('bi-exclamation-circle', 'Event ID missing', '', '<a href="events.html" class="btn btn-sm btn-sc-primary">Back to Events</a>');
      return;
    }
    try {
      const e = await SC_API.get(`/events/${id}`);
      document.title = `${e.title} | SmartCampus`;
      container.innerHTML = `
        <div class="sc-card">
          <div class="sc-card-body p-4">
            <div class="d-flex flex-wrap gap-2 mb-3">
              <span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(e.category)}</span>
              <span class="sc-badge ${e.is_upcoming ? 'sc-badge-success' : 'sc-badge-neutral'}">${e.is_upcoming ? 'Upcoming' : 'Past Event'}</span>
            </div>
            <h2 class="h4 fw-bold mb-3 sc-break-words">${SC_COMMON.escapeHtml(e.title)}</h2>
            <div class="row g-3 mb-4">
              <div class="col-12 col-sm-6 col-md-4">
                <div class="p-3 rounded-3 bg-light border">
                  <div class="small text-muted">Date &amp; Time</div>
                  <div class="fw-semibold small">${SC_COMMON.formatDate(e.event_date, true)}</div>
                </div>
              </div>
              <div class="col-12 col-sm-6 col-md-4">
                <div class="p-3 rounded-3 bg-light border">
                  <div class="small text-muted">Venue</div>
                  <div class="fw-semibold small">${SC_COMMON.escapeHtml(e.venue)}</div>
                </div>
              </div>
              <div class="col-12 col-sm-6 col-md-4">
                <div class="p-3 rounded-3 bg-light border">
                  <div class="small text-muted">Organizer</div>
                  <div class="fw-semibold small">${SC_COMMON.escapeHtml(e.organizer || 'JIS College of Engineering')}</div>
                </div>
              </div>
            </div>
            <p class="text-secondary sc-break-words" style="white-space:pre-line; line-height:1.7;">${SC_COMMON.escapeHtml(e.description)}</p>
            ${e.registration_link ? `<a href="${SC_COMMON.escapeHtml(e.registration_link)}" target="_blank" rel="noopener noreferrer" class="btn btn-sc-primary mt-2"><i class="bi bi-box-arrow-up-right me-1"></i>Event Registration</a>` : ''}
          </div>
        </div>
      `;
    } catch (err) {
      container.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Event not found', err.message, '<a href="events.html" class="btn btn-sm btn-sc-primary">Back to Events</a>');
    }
    return;
  }

  let currentScope = 'upcoming';
  const catSelect = document.getElementById('event-category');
  const searchInput = document.getElementById('event-search');
  SC_COMMON.populateSelect(catSelect, SC_CONFIG.EVENT_CATEGORIES, 'All');

  const loadEvents = async () => {
    const grid = document.getElementById('events-grid');
    grid.innerHTML = SC_COMMON.loadingState('Loading campus events...');
    const params = new URLSearchParams({ scope: currentScope, limit: '50' });
    if (catSelect.value !== 'All') params.set('category', catSelect.value);
    if (searchInput.value.trim()) params.set('search', searchInput.value.trim());

    try {
      const data = await SC_API.get(`/events?${params.toString()}`);
      if (!data.items.length) {
        grid.innerHTML = `<div class="col-12">${SC_COMMON.emptyState('bi-calendar-event', `No ${currentScope} events found`)}</div>`;
        return;
      }
      grid.innerHTML = data.items.map((e) => `
        <div class="col-12 col-md-6 col-lg-4">
          <div class="sc-card h-100 d-flex flex-column">
            <div class="sc-card-body d-flex flex-column flex-grow-1">
              <div class="d-flex justify-content-between align-items-center gap-2 mb-2">
                <span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(e.category)}</span>
                <span class="sc-badge ${e.is_upcoming ? 'sc-badge-success' : 'sc-badge-neutral'}">${e.is_upcoming ? 'Upcoming' : 'Past'}</span>
              </div>
              <h3 class="h6 fw-bold mb-2 sc-break-words">${SC_COMMON.escapeHtml(e.title)}</h3>
              <p class="small text-secondary flex-grow-1 sc-break-words">${SC_COMMON.escapeHtml(e.description.slice(0, 120))}${e.description.length > 120 ? '...' : ''}</p>
              <div class="small text-muted mb-3">
                <div><i class="bi bi-calendar3 me-1"></i>${SC_COMMON.formatDate(e.event_date, true)}</div>
                <div><i class="bi bi-geo-alt me-1"></i>${SC_COMMON.escapeHtml(e.venue)}</div>
              </div>
              <a href="event-details.html?id=${e.id}" class="btn btn-sc-outline btn-sm w-100">View Details</a>
            </div>
          </div>
        </div>
      `).join('');
    } catch (err) {
      grid.innerHTML = `<div class="col-12">${SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load events', err.message)}</div>`;
    }
  };

  document.querySelectorAll('[data-scope]').forEach((tab) => {
    tab.addEventListener('click', () => {
      document.querySelectorAll('[data-scope]').forEach((b) => b.classList.remove('active'));
      tab.classList.add('active');
      currentScope = tab.dataset.scope;
      loadEvents();
    });
  });
  catSelect.addEventListener('change', loadEvents);
  document.getElementById('event-apply').addEventListener('click', loadEvents);
  await loadEvents();
})();
