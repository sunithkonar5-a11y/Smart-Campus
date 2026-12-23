/** Faculty Notices list and Create Notice controller. */
(async () => {
  const isCreate = window.location.pathname.endsWith('create-notice.html');
  const user = await SC_NAV.initAppPage({
    role: 'faculty',
    activePage: isCreate ? 'create-notice' : 'notices',
    pageTitle: isCreate ? 'Publish Notice' : 'Notice Management'
  });
  if (!user) return;

  if (isCreate) {
    const catEl = document.getElementById('notice-cat');
    const deptEl = document.getElementById('notice-dept');
    SC_COMMON.populateSelect(catEl, SC_CONFIG.NOTICE_CATEGORIES, null);
    await SC_COMMON.loadDepartmentSelect(deptEl, 'All Departments');

    document.getElementById('create-notice-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const title = document.getElementById('notice-title').value.trim();
      const desc = document.getElementById('notice-desc').value.trim();
      if (title.length < 3 || desc.length < 5) {
        SC_COMMON.showInlineAlert('notice-alert', 'Please enter a valid title and description.', 'danger');
        return;
      }
      const fd = new FormData();
      fd.append('title', title);
      fd.append('description', desc);
      fd.append('category', catEl.value);
      if (deptEl.value) fd.append('department_id', deptEl.value);
      fd.append('is_important', document.getElementById('notice-important').checked ? 'true' : 'false');
      fd.append('status', 'Published');
      const file = document.getElementById('notice-file').files[0];
      if (file) fd.append('attachment', file);

      const btn = document.getElementById('notice-submit-btn');
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Publishing...';
      try {
        await SC_API.post('/notices', fd);
        SC_COMMON.toast('Notice published successfully!', 'success');
        setTimeout(() => { window.location.href = 'notices.html'; }, 400);
      } catch (err) {
        SC_COMMON.showInlineAlert('notice-alert', err.message, 'danger');
        btn.disabled = false;
        btn.textContent = 'Publish Notice';
      }
    });
    return;
  }

  const loadNotices = async () => {
    const box = document.getElementById('faculty-notices-list');
    box.innerHTML = SC_COMMON.loadingState('Loading notices...');
    try {
      const data = await SC_API.get('/notices?limit=50');
      if (!data.items.length) {
        box.innerHTML = SC_COMMON.emptyState('bi-megaphone', 'No notices found', '', '<a href="create-notice.html" class="btn btn-sm btn-sc-primary">Publish Notice</a>');
        return;
      }
      box.innerHTML = `
        <div class="table-responsive">
          <table class="table sc-table">
            <thead>
              <tr><th>Title</th><th>Category</th><th>Publisher</th><th>Date</th><th>Actions</th></tr>
            </thead>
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
                  <td>
                    ${n.publisher_id === user.id ? `<button type="button" class="btn btn-sm btn-outline-danger del-notice" data-id="${n.id}"><i class="bi bi-trash3"></i></button>` : '<span class="small text-muted">Read-only</span>'}
                  </td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>`;

      box.querySelectorAll('.del-notice').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await SC_MODAL.confirm({
            title: 'Delete Notice',
            message: 'Are you sure you want to permanently delete this notice?',
            confirmText: 'Delete'
          });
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
