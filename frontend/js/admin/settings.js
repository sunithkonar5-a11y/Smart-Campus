/** Admin Departments and System Settings controller. */
(async () => {
  const isSettings = window.location.pathname.endsWith('settings.html');
  const user = await SC_NAV.initAppPage({
    role: 'admin',
    activePage: isSettings ? 'settings' : 'departments',
    pageTitle: isSettings ? 'System Settings' : 'Department Management'
  });
  if (!user) return;

  if (isSettings) {
    try {
      const s = await SC_API.get('/settings');
      document.getElementById('set-inst').value = s.institution_name || '';
      document.getElementById('set-year').value = s.academic_year || '';
      document.getElementById('set-email').value = s.support_email || '';
      document.getElementById('set-phone').value = s.support_phone || '';
      document.getElementById('set-address').value = s.campus_address || '';
      document.getElementById('set-db').textContent = s.database_engine || 'SQLite';
      document.getElementById('set-ai-model').textContent = s.ai_model || 'openai/gpt-oss-120b';
      document.getElementById('set-ai-status').innerHTML = s.ai_configured === 'true'
        ? '<span class="sc-badge sc-badge-success">Groq API Key Configured</span>'
        : '<span class="sc-badge sc-badge-warning">Running Verified DB Fallback Mode</span>';
    } catch (err) {
      SC_COMMON.toast(err.message, 'error');
    }

    document.getElementById('settings-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await SC_API.put('/settings', {
          institution_name: document.getElementById('set-inst').value.trim(),
          academic_year: document.getElementById('set-year').value.trim(),
          support_email: document.getElementById('set-email').value.trim(),
          support_phone: document.getElementById('set-phone').value.trim(),
          campus_address: document.getElementById('set-address').value.trim()
        });
        SC_COMMON.showInlineAlert('settings-alert', 'System settings saved successfully.', 'success');
        SC_COMMON.toast('Settings updated!', 'success');
      } catch (err) {
        SC_COMMON.showInlineAlert('settings-alert', err.message, 'danger');
      }
    });
    return;
  }

  // Departments management mode
  const loadDepts = async () => {
    const box = document.getElementById('departments-wrap');
    box.innerHTML = SC_COMMON.loadingState('Loading departments...');
    try {
      const list = await SC_API.get('/departments');
      if (!list.length) {
        box.innerHTML = SC_COMMON.emptyState('bi-building', 'No departments configured');
        return;
      }
      box.innerHTML = `
        <div class="table-responsive">
          <table class="table sc-table">
            <thead><tr><th>Code</th><th>Department Name</th><th>HOD</th><th>Users</th><th>Action</th></tr></thead>
            <tbody>
              ${list.map((d) => `
                <tr>
                  <td><span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(d.code)}</span></td>
                  <td>
                    <div class="fw-semibold">${SC_COMMON.escapeHtml(d.name)}</div>
                    <div class="small text-muted">${SC_COMMON.escapeHtml(d.description || '')}</div>
                  </td>
                  <td class="small">${SC_COMMON.escapeHtml(d.hod_name || '—')}</td>
                  <td>${d.user_count}</td>
                  <td><button type="button" class="btn btn-sm btn-outline-danger del-dept" data-id="${d.id}"><i class="bi bi-trash3"></i></button></td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>`;

      box.querySelectorAll('.del-dept').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await SC_MODAL.confirm({ title: 'Delete Department', message: 'Remove this department from SmartCampus?', confirmText: 'Delete' });
          if (!ok) return;
          try {
            await SC_API.delete(`/departments/${btn.dataset.id}`);
            SC_COMMON.toast('Department deleted.', 'success');
            loadDepts();
          } catch (err) {
            SC_COMMON.toast(err.message, 'error');
          }
        });
      });
    } catch (err) {
      box.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load departments', err.message);
    }
  };

  document.getElementById('add-dept-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await SC_API.post('/departments', {
        name: document.getElementById('dept-name').value.trim(),
        code: document.getElementById('dept-code').value.trim(),
        hod_name: document.getElementById('dept-hod').value.trim() || null,
        description: document.getElementById('dept-desc').value.trim() || null
      });
      SC_COMMON.toast('Department added!', 'success');
      e.target.reset();
      bootstrap.Modal.getInstance(document.getElementById('addDeptModal')).hide();
      loadDepts();
    } catch (err) {
      SC_COMMON.toast(err.message, 'error');
    }
  });

  await loadDepts();
})();
