/** Student Notice Board and Notice Details controller. */
(async () => {
  const isDetail = window.location.pathname.endsWith('notice-details.html');
  const user = await SC_NAV.initAppPage({
    role: 'student',
    activePage: 'notices',
    pageTitle: isDetail ? 'Notice Details' : 'Notice Board'
  });
  if (!user) return;

  if (isDetail) {
    const id = SC_COMMON.getParam('id');
    const container = document.getElementById('notice-detail-container');
    if (!id) {
      container.innerHTML = SC_COMMON.emptyState('bi-exclamation-circle', 'Notice ID missing', '', '<a href="notices.html" class="btn btn-sm btn-sc-primary">Back to Notices</a>');
      return;
    }
    try {
      const n = await SC_API.get(`/notices/${id}`);
      document.title = `${n.title} | SmartCampus`;
      container.innerHTML = `
        <div class="sc-card">
          <div class="sc-card-body p-4">
            <div class="d-flex flex-wrap gap-2 mb-3">
              <span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(n.category)}</span>
              ${n.is_important ? '<span class="sc-badge sc-badge-danger"><i class="bi bi-exclamation-circle"></i> Important</span>' : ''}
              <span class="sc-badge sc-badge-neutral">${SC_COMMON.escapeHtml(n.department_name || 'All Departments')}</span>
            </div>
            <h2 class="h4 fw-bold mb-2 sc-break-words">${SC_COMMON.escapeHtml(n.title)}</h2>
            <div class="small text-muted mb-4">
              Published by <strong>${SC_COMMON.escapeHtml(n.publisher_name)}</strong> &bull;
              ${SC_COMMON.formatDate(n.published_at, true)}
            </div>
            <div class="text-secondary sc-break-words" style="white-space:pre-line; line-height:1.7;">${SC_COMMON.escapeHtml(n.description)}</div>
            ${n.has_attachment ? `
              <div class="mt-4 pt-3 border-top">
                <button type="button" id="download-att-btn" class="btn btn-sc-outline btn-sm">
                  <i class="bi bi-paperclip me-1"></i>Download Attachment (${SC_COMMON.escapeHtml(n.attachment_name)})
                </button>
              </div>` : ''}
          </div>
        </div>
      `;
      const attBtn = document.getElementById('download-att-btn');
      if (attBtn) {
        attBtn.addEventListener('click', async () => {
          try {
            await SC_API.downloadFile(`/notices/${n.id}/attachment`, n.attachment_name || 'attachment');
          } catch (err) {
            SC_COMMON.toast(err.message, 'error');
          }
        });
      }
    } catch (err) {
      container.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Notice not found', err.message, '<a href="notices.html" class="btn btn-sm btn-sc-primary">Back to Notices</a>');
    }
    return;
  }

  // Notice list mode
  const catSelect = document.getElementById('filter-category');
  const deptSelect = document.getElementById('filter-department');
  const searchInput = document.getElementById('filter-search');
  const impCheck = document.getElementById('filter-important');
  SC_COMMON.populateSelect(catSelect, SC_CONFIG.NOTICE_CATEGORIES, 'All');
  await SC_COMMON.loadDepartmentSelect(deptSelect, 'All Departments');

  const loadNotices = async () => {
    const listEl = document.getElementById('notices-list');
    listEl.innerHTML = SC_COMMON.loadingState('Loading official notices...');
    const params = new URLSearchParams({ limit: '50' });
    if (searchInput.value.trim()) params.set('search', searchInput.value.trim());
    if (catSelect.value && catSelect.value !== 'All') params.set('category', catSelect.value);
    if (deptSelect.value) params.set('department_id', deptSelect.value);
    if (impCheck.checked) params.set('important', 'true');

    try {
      const data = await SC_API.get(`/notices?${params.toString()}`);
      document.getElementById('notices-count').textContent = `${data.total} notice${data.total === 1 ? '' : 's'}`;
      if (!data.items.length) {
        listEl.innerHTML = SC_COMMON.emptyState('bi-megaphone', 'No matching notices', 'Try adjusting your search or category filter.');
        return;
      }
      listEl.innerHTML = data.items.map((n) => `
        <a href="notice-details.html?id=${n.id}" class="sc-notice-item ${n.is_important ? 'important' : ''}">
          <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-1">
            <h3 class="h6 fw-bold mb-0 sc-break-words">${SC_COMMON.escapeHtml(n.title)}</h3>
            <div class="d-flex gap-1 flex-wrap">
              ${n.is_important ? '<span class="sc-badge sc-badge-danger">Important</span>' : ''}
              <span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(n.category)}</span>
            </div>
          </div>
          <p class="small text-secondary mb-2 sc-break-words">${SC_COMMON.escapeHtml(n.description.slice(0, 180))}${n.description.length > 180 ? '...' : ''}</p>
          <div class="d-flex flex-wrap gap-3 text-muted" style="font-size:0.78rem;">
            <span><i class="bi bi-person me-1"></i>${SC_COMMON.escapeHtml(n.publisher_name)}</span>
            <span><i class="bi bi-building me-1"></i>${SC_COMMON.escapeHtml(n.department_name)}</span>
            <span><i class="bi bi-clock me-1"></i>${SC_COMMON.formatDate(n.published_at)}</span>
            ${n.has_attachment ? '<span><i class="bi bi-paperclip text-primary"></i> Attachment</span>' : ''}
          </div>
        </a>
      `).join('');
    } catch (err) {
      listEl.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load notices', err.message);
    }
  };

  document.getElementById('filter-apply').addEventListener('click', loadNotices);
  catSelect.addEventListener('change', loadNotices);
  deptSelect.addEventListener('change', loadNotices);
  impCheck.addEventListener('change', loadNotices);
  searchInput.addEventListener('keydown', (e) => { if (e.key === 'Enter') loadNotices(); });
  await loadNotices();
})();
