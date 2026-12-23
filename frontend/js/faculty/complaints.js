/** Faculty Assigned Complaints list and management controller. */
(async () => {
  const isDetail = window.location.pathname.endsWith('complaint-details.html');
  const user = await SC_NAV.initAppPage({
    role: 'faculty',
    activePage: 'complaints',
    pageTitle: isDetail ? 'Manage Assigned Complaint' : 'Assigned Complaints'
  });
  if (!user) return;

  if (isDetail) {
    const id = SC_COMMON.getParam('id');
    const container = document.getElementById('fac-complaint-detail');
    const loadDetail = async () => {
      try {
        const c = await SC_API.get(`/complaints/${id}`);
        container.innerHTML = `
          <div class="row g-4">
            <div class="col-12 col-lg-7">
              <div class="sc-card mb-4">
                <div class="sc-card-body">
                  <div class="d-flex justify-content-between align-items-center mb-2">
                    <span class="badge bg-dark font-monospace">${SC_COMMON.escapeHtml(c.ticket_number)}</span>
                    ${SC_COMMON.statusBadge(c.status)}
                  </div>
                  <h2 class="h5 fw-bold mb-2 sc-break-words">${SC_COMMON.escapeHtml(c.title)}</h2>
                  <div class="small text-muted mb-3">
                    Submitted by <strong>${SC_COMMON.escapeHtml(c.student_name)}</strong> &bull;
                    ${SC_COMMON.escapeHtml(c.category)} &bull; Priority: ${SC_COMMON.escapeHtml(c.priority)}
                  </div>
                  <p class="text-secondary sc-break-words" style="white-space:pre-line;">${SC_COMMON.escapeHtml(c.description)}</p>
                  ${c.has_attachment ? `<button type="button" id="fac-dl-att" class="btn btn-sc-outline btn-sm mt-2"><i class="bi bi-paperclip me-1"></i>Download ${SC_COMMON.escapeHtml(c.attachment_name)}</button>` : ''}
                </div>
              </div>

              <div class="sc-card">
                <div class="sc-card-header"><h3 class="h6 fw-bold">Update Status &amp; Add Comment</h3></div>
                <div class="sc-card-body">
                  <form id="fac-status-form">
                    <div class="mb-3">
                      <label for="new-status" class="form-label small fw-semibold">Status</label>
                      <select id="new-status" class="form-select"></select>
                    </div>
                    <div class="mb-3">
                      <label for="status-comment" class="form-label small fw-semibold">Progress Comment *</label>
                      <textarea id="status-comment" class="form-control" rows="3" required placeholder="Describe actions taken or resolution details..."></textarea>
                    </div>
                    <button type="submit" class="btn btn-sc-primary">Save Update</button>
                  </form>
                </div>
              </div>
            </div>

            <div class="col-12 col-lg-5">
              <div class="sc-card">
                <div class="sc-card-header"><h3 class="h6 fw-bold">Complaint History</h3></div>
                <div class="sc-card-body">
                  <div class="sc-timeline">
                    ${c.updates.map((u) => `
                      <div class="sc-timeline-item">
                        <span class="sc-timeline-dot"></span>
                        <div class="sc-timeline-card">
                          <div class="d-flex justify-content-between align-items-center mb-1">
                            <strong class="small">${SC_COMMON.escapeHtml(u.status)}</strong>
                            <span class="text-muted" style="font-size:0.72rem;">${SC_COMMON.formatDate(u.created_at, true)}</span>
                          </div>
                          <div class="small text-secondary mb-1 sc-break-words">${SC_COMMON.escapeHtml(u.comment)}</div>
                          <div class="text-muted" style="font-size:0.74rem;">${SC_COMMON.escapeHtml(u.updated_by_name)}</div>
                        </div>
                      </div>`).join('')}
                  </div>
                </div>
              </div>
            </div>
          </div>
        `;
        const statusSel = document.getElementById('new-status');
        SC_COMMON.populateSelect(statusSel, SC_CONFIG.COMPLAINT_STATUSES, null);
        statusSel.value = c.status;

        const dl = document.getElementById('fac-dl-att');
        if (dl) dl.addEventListener('click', () => SC_API.downloadFile(`/complaints/${c.id}/attachment`, c.attachment_name));

        document.getElementById('fac-status-form').addEventListener('submit', async (ev) => {
          ev.preventDefault();
          try {
            await SC_API.patch(`/complaints/${c.id}/status`, {
              status: statusSel.value,
              comment: document.getElementById('status-comment').value.trim()
            });
            SC_COMMON.toast('Complaint status updated.', 'success');
            loadDetail();
          } catch (err) {
            SC_COMMON.toast(err.message, 'error');
          }
        });
      } catch (err) {
        container.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Cannot load complaint', err.message);
      }
    };
    await loadDetail();
    return;
  }

  const box = document.getElementById('fac-complaints-list');
  const statusSel = document.getElementById('fac-comp-status');
  SC_COMMON.populateSelect(statusSel, SC_CONFIG.COMPLAINT_STATUSES, 'All');

  const loadList = async () => {
    box.innerHTML = SC_COMMON.loadingState('Loading assigned complaints...');
    const params = new URLSearchParams({ limit: '50' });
    if (statusSel.value !== 'All') params.set('status', statusSel.value);
    try {
      const data = await SC_API.get(`/complaints?${params.toString()}`);
      if (!data.items.length) {
        box.innerHTML = SC_COMMON.emptyState('bi-clipboard-check', 'No complaints assigned to you');
        return;
      }
      box.innerHTML = `
        <div class="table-responsive">
          <table class="table sc-table">
            <thead><tr><th>Ticket</th><th>Issue</th><th>Student</th><th>Category</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>
              ${data.items.map((c) => `
                <tr>
                  <td class="font-monospace small fw-semibold">${SC_COMMON.escapeHtml(c.ticket_number)}</td>
                  <td class="fw-semibold">${SC_COMMON.escapeHtml(c.title)}</td>
                  <td class="small">${SC_COMMON.escapeHtml(c.student_name)}</td>
                  <td>${SC_COMMON.escapeHtml(c.category)}</td>
                  <td>${SC_COMMON.statusBadge(c.status)}</td>
                  <td><a href="complaint-details.html?id=${c.id}" class="btn btn-sm btn-sc-outline">Manage</a></td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>`;
    } catch (err) {
      box.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load complaints', err.message);
    }
  };
  statusSel.addEventListener('change', loadList);
  await loadList();
})();
