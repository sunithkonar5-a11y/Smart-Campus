/** Admin Complaint Management, Assignment, and Resolution controller. */
(async () => {
  const user = await SC_NAV.initAppPage({ role: 'admin', activePage: 'complaints', pageTitle: 'Complaint Management' });
  if (!user) return;

  const statusSel = document.getElementById('adm-comp-status');
  const catSel = document.getElementById('adm-comp-cat');
  SC_COMMON.populateSelect(statusSel, SC_CONFIG.COMPLAINT_STATUSES, 'All');
  SC_COMMON.populateSelect(catSel, SC_CONFIG.COMPLAINT_CATEGORIES, 'All');

  let staffList = [];
  try {
    staffList = await SC_API.get('/users/staff');
  } catch (_e) {}

  const loadComplaints = async () => {
    const box = document.getElementById('adm-complaints-wrap');
    box.innerHTML = SC_COMMON.loadingState('Loading all complaints...');
    const params = new URLSearchParams({ limit: '100' });
    if (statusSel.value !== 'All') params.set('status', statusSel.value);
    if (catSel.value !== 'All') params.set('category', catSel.value);

    try {
      const data = await SC_API.get(`/complaints?${params.toString()}`);
      if (!data.items.length) {
        box.innerHTML = SC_COMMON.emptyState('bi-shield-check', 'No matching complaints found');
        return;
      }
      box.innerHTML = `
        <div class="table-responsive">
          <table class="table sc-table">
            <thead><tr><th>Ticket</th><th>Issue</th><th>Student</th><th>Assigned To</th><th>Status</th><th>Manage</th></tr></thead>
            <tbody>
              ${data.items.map((c) => `
                <tr>
                  <td class="font-monospace small fw-semibold text-nowrap">${SC_COMMON.escapeHtml(c.ticket_number)}</td>
                  <td>
                    <div class="fw-semibold">${SC_COMMON.escapeHtml(c.title)}</div>
                    <div class="small text-muted">${SC_COMMON.escapeHtml(c.category)} &bull; ${SC_COMMON.formatDate(c.created_at)}</div>
                  </td>
                  <td class="small">${SC_COMMON.escapeHtml(c.student_name)}</td>
                  <td class="small">${SC_COMMON.escapeHtml(c.assigned_to_name || 'Unassigned')}</td>
                  <td>${SC_COMMON.statusBadge(c.status)}</td>
                  <td><button type="button" class="btn btn-sm btn-sc-outline manage-comp" data-id="${c.id}">Manage</button></td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>`;

      box.querySelectorAll('.manage-comp').forEach((btn) => {
        btn.addEventListener('click', () => openManageModal(btn.dataset.id));
      });
    } catch (err) {
      box.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load complaints', err.message);
    }
  };

  const openManageModal = async (id) => {
    try {
      const c = await SC_API.get(`/complaints/${id}`);
      document.getElementById('mc-title').textContent = `${c.ticket_number}: ${c.title}`;
      document.getElementById('mc-desc').textContent = c.description;
      document.getElementById('mc-meta').textContent = `Submitted by ${c.student_name} (${c.student_email}) • Category: ${c.category}`;
      document.getElementById('mc-id').value = c.id;

      const assignSel = document.getElementById('mc-assign');
      SC_COMMON.populateSelect(
        assignSel,
        staffList.map((s) => ({ value: String(s.id), label: `${s.full_name} (${s.role})` })),
        'Select staff member'
      );
      if (c.assigned_to_id) assignSel.value = String(c.assigned_to_id);

      const stSel = document.getElementById('mc-status');
      SC_COMMON.populateSelect(stSel, SC_CONFIG.COMPLAINT_STATUSES, null);
      stSel.value = c.status;

      document.getElementById('mc-history').innerHTML = c.updates.map((u) => `
        <div class="small border-bottom pb-2 mb-2">
          <strong>${SC_COMMON.escapeHtml(u.status)}</strong> &bull;
          <span class="text-muted">${SC_COMMON.escapeHtml(u.updated_by_name)} (${SC_COMMON.formatDate(u.created_at, true)})</span>
          <div class="text-secondary">${SC_COMMON.escapeHtml(u.comment)}</div>
        </div>`).join('');

      new bootstrap.Modal(document.getElementById('manageCompModal')).show();
    } catch (err) {
      SC_COMMON.toast(err.message, 'error');
    }
  };

  document.getElementById('mc-assign-btn').addEventListener('click', async () => {
    const id = document.getElementById('mc-id').value;
    const assignee = document.getElementById('mc-assign').value;
    if (!assignee) { SC_COMMON.toast('Select a staff member first.', 'warning'); return; }
    try {
      await SC_API.post(`/complaints/${id}/assign`, { assigned_to_id: Number(assignee) });
      SC_COMMON.toast('Complaint assigned successfully!', 'success');
      bootstrap.Modal.getInstance(document.getElementById('manageCompModal')).hide();
      loadComplaints();
    } catch (err) {
      SC_COMMON.toast(err.message, 'error');
    }
  });

  document.getElementById('mc-status-btn').addEventListener('click', async () => {
    const id = document.getElementById('mc-id').value;
    try {
      await SC_API.patch(`/complaints/${id}/status`, {
        status: document.getElementById('mc-status').value,
        comment: document.getElementById('mc-comment').value.trim() || null
      });
      SC_COMMON.toast('Complaint status updated!', 'success');
      document.getElementById('mc-comment').value = '';
      bootstrap.Modal.getInstance(document.getElementById('manageCompModal')).hide();
      loadComplaints();
    } catch (err) {
      SC_COMMON.toast(err.message, 'error');
    }
  });

  statusSel.addEventListener('change', loadComplaints);
  catSel.addEventListener('change', loadComplaints);
  await loadComplaints();
})();
