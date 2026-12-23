/** Admin Notices management and Create Notice controller. */
(async () => {
  const isCreate = window.location.pathname.endsWith('create-notice.html');
  const user = await SC_NAV.initAppPage({
    role: 'admin',
    activePage: 'notices',
    pageTitle: isCreate ? 'Create Notice' : 'Notice Management'
  });
  if (!user) return;

  if (isCreate) {
    const catEl = document.getElementById('notice-cat');
    const deptEl = document.getElementById('notice-dept');
    SC_COMMON.populateSelect(catEl, SC_CONFIG.NOTICE_CATEGORIES, null);
    await SC_COMMON.loadDepartmentSelect(deptEl, 'All Departments');

    document.getElementById('create-notice-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const fd = new FormData();
      fd.append('title', document.getElementById('notice-title').value.trim());
      fd.append('description', document.getElementById('notice-desc').value.trim());
      fd.append('category', catEl.value);
      if (deptEl.value) fd.append('department_id', deptEl.value);
      fd.append('is_important', document.getElementById('notice-important').checked ? 'true' : 'false');
      fd.append('status', 'Published');
      const file = document.getElementById('notice-file').files[0];
      if (file) fd.append('attachment', file);

      try {
        await SC_API.post('/notices', fd);
        SC_COMMON.toast('Official notice published!', 'success');
        setTimeout(() => { window.location.href = 'notices.html'; }, 350);
      } catch (err) {
        SC_COMMON.showInlineAlert('notice-alert', err.message, 'danger');
      }
    });
    return;
  }

  const loadNotices = async () => {
    const box = document.getElementById('admin-notices-wrap');
    box.innerHTML = SC_COMMON.loadingState('Loading notices...');
    try {
      const data = await SC_API.get('/notices?limit=100');
      if (!data.items.length) {
        box.innerHTML = SC_COMMON.emptyState('bi-megaphone', 'No notices published yet');
        return;
      }
      box.innerHTML = `
        <div class="table-responsive">
          <table class="table sc-table">
            <thead><tr><th>Title</th><th>Category</th><th>Publisher</th><th>Date</th><th>Action</th></tr></thead>
            <tbody>
              ${data.items.map((n) => `
                <tr>
                  <td>
                    <div class="fw-semibold">${SC_COMMON.escapeHtml(n.title)}</div>
                    ${n.is_important ? '<span class="sc-badge sc-badge-danger mt-1">Important</span>' : ''}
                  </td>
                  <td><span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(n.category)}</span></td>
                  <td class="small">${SC_COMMON.escapeHtml(n.publisher_name)}</td>
                  <td class="small text-muted text-nowrap">${SC_COMMON.formatDate(n.published_at)}</td>
                  <td><button type="button" class="btn btn-sm btn-outline-danger del-notice" data-id="${n.id}"><i class="bi bi-trash3"></i> Delete</button></td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>`;

      box.querySelectorAll('.del-notice').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await SC_MODAL.confirm({ title: 'Delete Notice', message: 'Permanently delete this notice?', confirmText: 'Delete' });
          if (!ok) return;
          try {
            await SC_API.delete(`/notices/${btn.dataset.id}`);
            SC_COMMON.toast('Notice deleted.', 'success');
            loadNotices();
          } catch (err) {
            SC_COMMON.toast(err.message, 'error');
          }
        });
      });
    } catch (err) {
      box.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load notices', err.message);
    }
  };
  await loadNotices();
})();
