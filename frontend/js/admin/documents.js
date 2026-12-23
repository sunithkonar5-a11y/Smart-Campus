/** Admin Official Document Management controller (PDF, DOCX, XLSX). */
(async () => {
  const user = await SC_NAV.initAppPage({ role: 'admin', activePage: 'documents', pageTitle: 'Document Management' });
  if (!user) return;

  const deptEl = document.getElementById('doc-dept');
  await SC_COMMON.loadDepartmentSelect(deptEl, 'All Departments');

  const loadDocs = async () => {
    const box = document.getElementById('admin-docs-wrap');
    box.innerHTML = SC_COMMON.loadingState('Loading official documents...');
    try {
      const data = await SC_API.get('/documents?limit=100');
      if (!data.items.length) {
        box.innerHTML = SC_COMMON.emptyState('bi-folder2-open', 'No documents uploaded yet', 'Upload official PDF, DOCX, or XLSX resources using the button above.');
        return;
      }
      box.innerHTML = `
        <div class="table-responsive">
          <table class="table sc-table">
            <thead><tr><th>Title</th><th>Type / Size</th><th>Category</th><th>Uploaded</th><th>Actions</th></tr></thead>
            <tbody>
              ${data.items.map((d) => `
                <tr>
                  <td>
                    <div class="fw-semibold">${SC_COMMON.escapeHtml(d.title)}</div>
                    <div class="small text-muted">${SC_COMMON.escapeHtml(d.file_name)}</div>
                  </td>
                  <td><span class="sc-badge sc-badge-info">${SC_COMMON.escapeHtml(d.file_type)}</span> <span class="small text-muted ms-1">${SC_COMMON.formatFileSize(d.file_size_bytes)}</span></td>
                  <td class="small">${SC_COMMON.escapeHtml(d.category)}</td>
                  <td class="small text-muted text-nowrap">${SC_COMMON.formatDate(d.uploaded_at)}</td>
                  <td class="text-nowrap">
                    <button type="button" class="btn btn-sm btn-sc-outline dl-doc me-1" data-id="${d.id}" data-name="${SC_COMMON.escapeHtml(d.file_name)}"><i class="bi bi-download"></i></button>
                    <button type="button" class="btn btn-sm btn-outline-danger del-doc" data-id="${d.id}"><i class="bi bi-trash3"></i></button>
                  </td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>`;

      box.querySelectorAll('.dl-doc').forEach((btn) => {
        btn.addEventListener('click', () => SC_API.downloadFile(`/documents/${btn.dataset.id}/download`, btn.dataset.name));
      });
      box.querySelectorAll('.del-doc').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await SC_MODAL.confirm({ title: 'Delete Document', message: 'Permanently delete this document file and metadata?', confirmText: 'Delete' });
          if (!ok) return;
          try {
            await SC_API.delete(`/documents/${btn.dataset.id}`);
            SC_COMMON.toast('Document deleted.', 'success');
            loadDocs();
          } catch (err) {
            SC_COMMON.toast(err.message, 'error');
          }
        });
      });
    } catch (err) {
      box.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load documents', err.message);
    }
  };

  document.getElementById('upload-doc-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const fileInput = document.getElementById('doc-file');
    if (!fileInput.files[0]) {
      SC_COMMON.toast('Please select a PDF, DOCX, or XLSX file.', 'warning');
      return;
    }
    const fd = new FormData();
    fd.append('title', document.getElementById('doc-title').value.trim());
    fd.append('category', document.getElementById('doc-cat').value);
    fd.append('description', document.getElementById('doc-desc').value.trim());
    if (deptEl.value) fd.append('department_id', deptEl.value);
    fd.append('file', fileInput.files[0]);

    try {
      await SC_API.post('/documents', fd);
      SC_COMMON.toast('Document uploaded successfully!', 'success');
      e.target.reset();
      const modal = bootstrap.Modal.getInstance(document.getElementById('uploadDocModal'));
      if (modal) modal.hide();
      loadDocs();
    } catch (err) {
      SC_COMMON.toast(err.message, 'error');
    }
  });

  await loadDocs();
})();
