/** Admin Academics and Examination Schedule management controller. */
(async () => {
  const isExam = window.location.pathname.endsWith('exam-schedule.html');
  const user = await SC_NAV.initAppPage({
    role: 'admin',
    activePage: isExam ? 'exams' : 'academics',
    pageTitle: isExam ? 'Exam Schedule Management' : 'Academic Management'
  });
  if (!user) return;

  const deptEl = document.getElementById('adm-acad-dept');
  const catEl = document.getElementById('adm-acad-cat');
  if (catEl) SC_COMMON.populateSelect(catEl, SC_CONFIG.ACADEMIC_CATEGORIES, null);
  await SC_COMMON.loadDepartmentSelect(deptEl, 'All Departments');

  const loadList = async () => {
    const box = document.getElementById('adm-acad-wrap');
    box.innerHTML = SC_COMMON.loadingState('Loading records...');
    const params = new URLSearchParams({ limit: '100' });
    if (isExam) params.set('category', 'Examination Schedule');
    try {
      const data = await SC_API.get(`/academics?${params.toString()}`);
      if (!data.items.length) {
        box.innerHTML = SC_COMMON.emptyState('bi-journal-bookmark', 'No records found');
        return;
      }
      box.innerHTML = `
        <div class="table-responsive">
          <table class="table sc-table">
            <thead><tr><th>Date</th><th>Title</th><th>${isExam ? 'Code & Slot' : 'Category'}</th><th>Dept / Sem</th><th>Action</th></tr></thead>
            <tbody>
              ${data.items.map((r) => `
                <tr>
                  <td class="small text-nowrap fw-semibold">${SC_COMMON.formatDate(r.event_date)}</td>
                  <td class="fw-semibold">${SC_COMMON.escapeHtml(r.title)}</td>
                  <td class="small">${isExam ? `${SC_COMMON.escapeHtml(r.subject_code || '—')} • ${SC_COMMON.escapeHtml(r.time_slot || 'TBA')}` : `<span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(r.category)}</span>`}</td>
                  <td class="small">${SC_COMMON.escapeHtml(r.department_code)} ${r.semester ? `• Sem ${r.semester}` : ''}</td>
                  <td><button type="button" class="btn btn-sm btn-outline-danger del-acad" data-id="${r.id}"><i class="bi bi-trash3"></i></button></td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>`;

      box.querySelectorAll('.del-acad').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await SC_MODAL.confirm({ title: 'Delete Record', message: 'Remove this academic record permanently?', confirmText: 'Delete' });
          if (!ok) return;
          try {
            await SC_API.delete(`/academics/${btn.dataset.id}`);
            SC_COMMON.toast('Record deleted.', 'success');
            loadList();
          } catch (err) {
            SC_COMMON.toast(err.message, 'error');
          }
        });
      });
    } catch (err) {
      box.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load data', err.message);
    }
  };

  document.getElementById('adm-acad-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await SC_API.post('/academics', {
        title: document.getElementById('adm-acad-title').value.trim(),
        category: isExam ? 'Examination Schedule' : catEl.value,
        description: document.getElementById('adm-acad-desc').value.trim(),
        department_id: deptEl.value ? Number(deptEl.value) : null,
        semester: document.getElementById('adm-acad-sem').value ? Number(document.getElementById('adm-acad-sem').value) : null,
        event_date: document.getElementById('adm-acad-date').value || null,
        subject_code: document.getElementById('adm-acad-code')?.value.trim() || null,
        time_slot: document.getElementById('adm-acad-slot')?.value.trim() || null,
        venue: document.getElementById('adm-acad-venue')?.value.trim() || null
      });
      SC_COMMON.toast(isExam ? 'Exam schedule added!' : 'Academic record added!', 'success');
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
