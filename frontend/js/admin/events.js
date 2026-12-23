/** Admin Events management and Create Event controller. */
(async () => {
  const isCreate = window.location.pathname.endsWith('create-event.html');
  const user = await SC_NAV.initAppPage({
    role: 'admin',
    activePage: 'events',
    pageTitle: isCreate ? 'Create Event' : 'Event Management'
  });
  if (!user) return;

  if (isCreate) {
    const catEl = document.getElementById('ev-cat');
    SC_COMMON.populateSelect(catEl, SC_CONFIG.EVENT_CATEGORIES, null);
    document.getElementById('create-event-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const dateVal = document.getElementById('ev-date').value;
      if (!dateVal) {
        SC_COMMON.showInlineAlert('event-alert', 'Please select the event date and time.', 'danger');
        return;
      }
      try {
        await SC_API.post('/events', {
          title: document.getElementById('ev-title').value.trim(),
          category: catEl.value,
          event_date: new Date(dateVal).toISOString(),
          venue: document.getElementById('ev-venue').value.trim(),
          organizer: document.getElementById('ev-organizer').value.trim() || null,
          description: document.getElementById('ev-desc').value.trim(),
          registration_link: document.getElementById('ev-reg').value.trim() || null,
          is_featured: document.getElementById('ev-featured').checked
        });
        SC_COMMON.toast('Campus event created!', 'success');
        setTimeout(() => { window.location.href = 'events.html'; }, 350);
      } catch (err) {
        SC_COMMON.showInlineAlert('event-alert', err.message, 'danger');
      }
    });
    return;
  }

  const loadEvents = async () => {
    const box = document.getElementById('admin-events-wrap');
    box.innerHTML = SC_COMMON.loadingState('Loading events...');
    try {
      const data = await SC_API.get('/events?scope=all&limit=100');
      if (!data.items.length) {
        box.innerHTML = SC_COMMON.emptyState('bi-calendar-event', 'No events created yet');
        return;
      }
      box.innerHTML = `
        <div class="table-responsive">
          <table class="table sc-table">
            <thead><tr><th>Event</th><th>Category</th><th>Date</th><th>Venue</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>
              ${data.items.map((e) => `
                <tr>
                  <td class="fw-semibold">${SC_COMMON.escapeHtml(e.title)}</td>
                  <td><span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(e.category)}</span></td>
                  <td class="small text-nowrap">${SC_COMMON.formatDate(e.event_date, true)}</td>
                  <td class="small">${SC_COMMON.escapeHtml(e.venue)}</td>
                  <td><span class="sc-badge ${e.is_upcoming ? 'sc-badge-success' : 'sc-badge-neutral'}">${e.is_upcoming ? 'Upcoming' : 'Past'}</span></td>
                  <td><button type="button" class="btn btn-sm btn-outline-danger del-event" data-id="${e.id}"><i class="bi bi-trash3"></i> Delete</button></td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>`;

      box.querySelectorAll('.del-event').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await SC_MODAL.confirm({ title: 'Delete Event', message: 'Permanently delete this campus event?', confirmText: 'Delete' });
          if (!ok) return;
          try {
            await SC_API.delete(`/events/${btn.dataset.id}`);
            SC_COMMON.toast('Event deleted.', 'success');
            loadEvents();
          } catch (err) {
            SC_COMMON.toast(err.message, 'error');
          }
        });
      });
    } catch (err) {
      box.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load events', err.message);
    }
  };
  await loadEvents();
})();
