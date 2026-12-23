/** Student Academic Information & Exam Schedule controller. */
(async () => {
  const isExamPage = window.location.pathname.endsWith('exam-schedule.html');
  const user = await SC_NAV.initAppPage({
    role: 'student',
    activePage: isExamPage ? 'exams' : 'academics',
    pageTitle: isExamPage ? 'Examination Schedule' : 'Academic Information'
  });
  if (!user) return;

  const deptSelect = document.getElementById('acad-dept');
  const semSelect = document.getElementById('acad-sem');
  const catSelect = document.getElementById('acad-cat');
  const searchInput = document.getElementById('acad-search');

  if (catSelect) {
    SC_COMMON.populateSelect(catSelect, SC_CONFIG.ACADEMIC_CATEGORIES, 'All');
  }
  await SC_COMMON.loadDepartmentSelect(deptSelect, 'All Departments');

  const loadRecords = async () => {
    const tbody = document.getElementById('academics-container');
    tbody.innerHTML = SC_COMMON.loadingState('Loading academic records...');
    const params = new URLSearchParams({ limit: '100' });
    if (isExamPage) {
      params.set('category', 'Examination Schedule');
    } else if (catSelect && catSelect.value && catSelect.value !== 'All') {
      params.set('category', catSelect.value);
    }
    if (deptSelect && deptSelect.value) params.set('department_id', deptSelect.value);
    if (semSelect && semSelect.value) params.set('semester', semSelect.value);
    if (searchInput && searchInput.value.trim()) params.set('search', searchInput.value.trim());

    try {
      const data = await SC_API.get(`/academics?${params.toString()}`);
      if (!data.items.length) {
        tbody.innerHTML = SC_COMMON.emptyState(
          isExamPage ? 'bi-calendar-check' : 'bi-journal-bookmark',
          isExamPage ? 'No examinations scheduled' : 'No academic records found',
          'Try changing your department or semester filters.'
        );
        return;
      }

      if (isExamPage) {
        tbody.innerHTML = `
          <div class="table-responsive">
            <table class="table sc-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Subject &amp; Code</th>
                  <th>Department / Sem</th>
                  <th>Time Slot</th>
                  <th>Venue</th>
                </tr>
              </thead>
              <tbody>
                ${data.items.map((r) => `
                  <tr>
                    <td class="text-nowrap fw-semibold">${SC_COMMON.formatDate(r.event_date)}</td>
                    <td>
                      <div class="fw-semibold">${SC_COMMON.escapeHtml(r.title)}</div>
                      <div class="small text-muted">${SC_COMMON.escapeHtml(r.subject_code || 'N/A')}</div>
                    </td>
                    <td>${SC_COMMON.escapeHtml(r.department_code)} ${r.semester ? `&bull; Sem ${r.semester}` : ''}</td>
                    <td class="text-nowrap">${SC_COMMON.escapeHtml(r.time_slot || 'TBA')}</td>
                    <td>${SC_COMMON.escapeHtml(r.venue || 'TBA')}</td>
                  </tr>`).join('')}
              </tbody>
            </table>
          </div>`;
      } else {
        tbody.innerHTML = `<div class="row g-3 p-3">${data.items.map((r) => `
          <div class="col-12 col-md-6">
            <div class="border rounded-3 p-3 h-100 bg-white">
              <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
                <span class="sc-badge sc-badge-primary">${SC_COMMON.escapeHtml(r.category)}</span>
                <span class="small fw-semibold text-muted">${SC_COMMON.formatDate(r.event_date)}${r.end_date ? ` - ${SC_COMMON.formatDate(r.end_date)}` : ''}</span>
              </div>
              <h3 class="h6 fw-bold mb-1 sc-break-words">${SC_COMMON.escapeHtml(r.title)}</h3>
              <p class="small text-secondary mb-2 sc-break-words">${SC_COMMON.escapeHtml(r.description)}</p>
              <div class="d-flex flex-wrap gap-2 text-muted" style="font-size:0.78rem;">
                <span><i class="bi bi-building me-1"></i>${SC_COMMON.escapeHtml(r.department_name)}</span>
                ${r.semester ? `<span>&bull; Semester ${r.semester}</span>` : ''}
                ${r.venue ? `<span>&bull; ${SC_COMMON.escapeHtml(r.venue)}</span>` : ''}
              </div>
            </div>
          </div>`).join('')}</div>`;
      }
    } catch (err) {
      tbody.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load data', err.message);
    }
  };

  if (deptSelect) deptSelect.addEventListener('change', loadRecords);
  if (semSelect) semSelect.addEventListener('change', loadRecords);
  if (catSelect) catSelect.addEventListener('change', loadRecords);
  const applyBtn = document.getElementById('acad-apply');
  if (applyBtn) applyBtn.addEventListener('click', loadRecords);
  await loadRecords();
})();
