/** Faculty Academic Information view & add controller. */
(async () => {
  const user = await SC_NAV.initAppPage({ role: 'faculty', activePage: 'academics', pageTitle: 'Academic Information' });
  if (!user) return;

  const catEl = document.getElementById('fac-acad-cat');
  const deptEl = document.getElementById('fac-acad-dept');
  SC_COMMON.populateSelect(catEl, SC_CONFIG.ACADEMIC_CATEGORIES, null);
  await SC_COMMON.loadDepartmentSelect(deptEl, 'All Departments');

  const loadList = async () => {
    const box = document.getElementById('fac-acad-list');
    box.innerHTML = SC_COMMON.loadingState('Loading academic records...');
    try {
      const data = await SC_API.get('/academics?limit=100');
      if (!data.items.length) {
        box.innerHTML = SC_COMMON.emptyState('bi-journal-bookmark', 'No academic records yet');
        return;
      }
      box.innerHTML = `
        <div class="table-responsive">
          <table class="table sc-table">
            <thead><tr><th>Date</th><th>Title</th><th>Category</th><th>Department</th><th>Details</th></tr></thead>
            <tbody>
              ${data.items.map((r) => `
                <tr>
                  <td class="text-nowrap small fw-semibold">${SC_COMMON.formatDate(r.event_date)}</td>
                  <td class="fw-semibold">${SC_COMMON.escapeHtml(r.title)}</td>
                  <td><span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(r.category)}</span></td>
                  <td class="small">${SC_COMMON.escapeHtml(r.department_code)} ${r.semester ? `• Sem ${r.semester}` : ''}</td>
                  <td class="small text-secondary">${SC_COMMON.escapeHtml(r.description.slice(0, 90))}${r.description.length > 90 ? '...' : ''}</td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>`;
    } catch (err) {
      box.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load academics', err.message);
    }
  };

  document.getElementById('fac-acad-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await SC_API.post('/academics', {
        title: document.getElementById('fac-acad-title').value.trim(),
        category: catEl.value,
        description: document.getElementById('fac-acad-desc').value.trim(),
        department_id: deptEl.value ? Number(deptEl.value) : null,
        semester: document.getElementById('fac-acad-sem').value ? Number(document.getElementById('fac-acad-sem').value) : null,
        event_date: document.getElementById('fac-acad-date').value || null
      });
      SC_COMMON.toast('Academic update published!', 'success');
      e.target.reset();
      const modal = bootstrap.Modal.getInstance(document.getElementById('addAcadModal'));
      if (modal) modal.hide();
      loadList();
    } catch (err) {
      SC_COMMON.toast(err.message, 'error');
    }
  });

  await loadList();
})();
