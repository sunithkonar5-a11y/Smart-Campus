/** Student Complaint list, submission, and details controller. */
(async () => {
  const path = window.location.pathname;
  const isSubmit = path.endsWith('submit-complaint.html');
  const isDetail = path.endsWith('complaint-details.html');
  const user = await SC_NAV.initAppPage({
    role: 'student',
    activePage: 'complaints',
    pageTitle: isSubmit ? 'Submit Complaint' : isDetail ? 'Complaint Details' : 'My Complaints'
  });
  if (!user) return;

  if (isSubmit) {
    const catEl = document.getElementById('comp-category');
    SC_COMMON.populateSelect(catEl, SC_CONFIG.COMPLAINT_CATEGORIES, null);
    document.getElementById('complaint-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const title = document.getElementById('comp-title').value.trim();
      const category = catEl.value;
      const priority = document.getElementById('comp-priority').value;
      const description = document.getElementById('comp-description').value.trim();
      const fileInput = document.getElementById('comp-attachment');
      if (title.length < 3 || description.length < 10) {
        SC_COMMON.showInlineAlert('submit-alert', 'Please enter a valid title (3+ chars) and detailed description (10+ chars).', 'danger');
        return;
      }

      const fd = new FormData();
      fd.append('title', title);
      fd.append('category', category);
      fd.append('priority', priority);
      fd.append('description', description);
      if (fileInput.files[0]) fd.append('attachment', fileInput.files[0]);

      const btn = document.getElementById('comp-submit-btn');
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Submitting...';
      try {
        const res = await SC_API.post('/complaints', fd);
        SC_COMMON.toast(`Complaint ${res.ticket_number} submitted successfully!`, 'success');
        setTimeout(() => { window.location.href = `complaint-details.html?id=${res.id}`; }, 450);
      } catch (err) {
        SC_COMMON.showInlineAlert('submit-alert', err.message, 'danger');
        btn.disabled = false;
        btn.textContent = 'Submit Complaint';
      }
    });
    return;
  }

  if (isDetail) {
    const id = SC_COMMON.getParam('id');
    const container = document.getElementById('complaint-detail-container');
    const loadDetail = async () => {
      if (!id) {
        container.innerHTML = SC_COMMON.emptyState('bi-exclamation-circle', 'Complaint ID missing', '', '<a href="complaints.html" class="btn btn-sm btn-sc-primary">Back to Complaints</a>');
        return;
      }
      try {
        const c = await SC_API.get(`/complaints/${id}`);
        container.innerHTML = `
          <div class="row g-4">
            <div class="col-12 col-lg-7">
              <div class="sc-card mb-4">
                <div class="sc-card-body">
                  <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                    <span class="badge bg-dark font-monospace">${SC_COMMON.escapeHtml(c.ticket_number)}</span>
                    ${SC_COMMON.statusBadge(c.status)}
                  </div>
                  <h2 class="h5 fw-bold mb-2 sc-break-words">${SC_COMMON.escapeHtml(c.title)}</h2>
                  <div class="small text-muted mb-3">
                    Category: <strong>${SC_COMMON.escapeHtml(c.category)}</strong> &bull;
                    Priority: <strong>${SC_COMMON.escapeHtml(c.priority)}</strong> &bull;
                    Submitted: ${SC_COMMON.formatDate(c.created_at, true)}
                  </div>
                  <p class="text-secondary sc-break-words mb-3" style="white-space:pre-line;">${SC_COMMON.escapeHtml(c.description)}</p>
                  <div class="small text-muted">
                    Assigned to: <strong>${SC_COMMON.escapeHtml(c.assigned_to_name || 'Awaiting assignment')}</strong>
                  </div>
                  ${c.has_attachment ? `
                    <button type="button" id="comp-dl-att" class="btn btn-sc-outline btn-sm mt-3">
                      <i class="bi bi-paperclip me-1"></i>Download ${SC_COMMON.escapeHtml(c.attachment_name)}
                    </button>` : ''}
                </div>
              </div>

              <div class="sc-card">
                <div class="sc-card-header"><h3 class="h6 fw-bold">Add Follow-Up Reply</h3></div>
                <div class="sc-card-body">
                  <form id="reply-form">
                    <textarea id="reply-comment" class="form-control mb-3" rows="3" required placeholder="Add extra details or follow-up information..."></textarea>
                    <button type="submit" class="btn btn-sc-primary btn-sm">Post Comment</button>
                  </form>
                </div>
              </div>
            </div>

            <div class="col-12 col-lg-5">
              <div class="sc-card">
                <div class="sc-card-header"><h3 class="h6 fw-bold">Progress Timeline</h3></div>
                <div class="sc-card-body">
                  <div class="sc-timeline">
                    ${c.updates.map((u) => `
                      <div class="sc-timeline-item">
                        <span class="sc-timeline-dot"></span>
                        <div class="sc-timeline-card">
                          <div class="d-flex justify-content-between align-items-center gap-2 mb-1">
                            <strong class="small">${SC_COMMON.escapeHtml(u.status)}</strong>
                            <span class="text-muted" style="font-size:0.72rem;">${SC_COMMON.formatDate(u.created_at, true)}</span>
                          </div>
                          <div class="small text-secondary sc-break-words mb-1">${SC_COMMON.escapeHtml(u.comment)}</div>
                          <div class="text-muted" style="font-size:0.74rem;">By ${SC_COMMON.escapeHtml(u.updated_by_name)}</div>
                        </div>
                      </div>`).join('')}
                  </div>
                </div>
              </div>
            </div>
          </div>
        `;
        const dlBtn = document.getElementById('comp-dl-att');
        if (dlBtn) {
          dlBtn.addEventListener('click', () => SC_API.downloadFile(`/complaints/${c.id}/attachment`, c.attachment_name));
        }
        document.getElementById('reply-form').addEventListener('submit', async (ev) => {
          ev.preventDefault();
          const comment = document.getElementById('reply-comment').value.trim();
          if (comment.length < 2) return;
          try {
            await SC_API.post(`/complaints/${c.id}/updates`, { comment });
            SC_COMMON.toast('Follow-up reply posted.', 'success');
            loadDetail();
          } catch (err) {
            SC_COMMON.toast(err.message, 'error');
          }
        });
      } catch (err) {
        container.innerHTML = SC_COMMON.emptyState('bi-shield-x', 'Unable to view complaint', err.message, '<a href="complaints.html" class="btn btn-sm btn-sc-primary">Back to Complaints</a>');
      }
    };
    await loadDetail();
    return;
  }

  // Complaint list mode
  const statusSel = document.getElementById('comp-filter-status');
  const catSel = document.getElementById('comp-filter-cat');
  SC_COMMON.populateSelect(statusSel, SC_CONFIG.COMPLAINT_STATUSES, 'All');
  SC_COMMON.populateSelect(catSel, SC_CONFIG.COMPLAINT_CATEGORIES, 'All');

  const loadList = async () => {
    const box = document.getElementById('complaints-list');
    box.innerHTML = SC_COMMON.loadingState('Loading your complaints...');
    const params = new URLSearchParams({ limit: '50' });
    if (statusSel.value !== 'All') params.set('status', statusSel.value);
    if (catSel.value !== 'All') params.set('category', catSel.value);

    try {
      const data = await SC_API.get(`/complaints?${params.toString()}`);
      if (!data.items.length) {
        box.innerHTML = SC_COMMON.emptyState('bi-chat-left-text', 'No complaints found', 'Need help with campus facilities or Wi-Fi? Submit a complaint anytime.', '<a href="submit-complaint.html" class="btn btn-sc-primary btn-sm">Submit Complaint</a>');
        return;
      }
      box.innerHTML = `
        <div class="table-responsive">
          <table class="table sc-table">
            <thead>
              <tr>
                <th>Ticket</th>
                <th>Title</th>
                <th>Category</th>
                <th>Status</th>
                <th>Submitted</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              ${data.items.map((c) => `
                <tr>
                  <td class="font-monospace small fw-semibold text-nowrap">${SC_COMMON.escapeHtml(c.ticket_number)}</td>
                  <td class="fw-semibold">${SC_COMMON.escapeHtml(c.title)}</td>
                  <td>${SC_COMMON.escapeHtml(c.category)}</td>
                  <td>${SC_COMMON.statusBadge(c.status)}</td>
                  <td class="text-nowrap small text-muted">${SC_COMMON.formatDate(c.created_at)}</td>
                  <td><a href="complaint-details.html?id=${c.id}" class="btn btn-sm btn-sc-outline">Track</a></td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>`;
    } catch (err) {
      box.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load complaints', err.message);
    }
  };

  statusSel.addEventListener('change', loadList);
  catSel.addEventListener('change', loadList);
  await loadList();
})();
