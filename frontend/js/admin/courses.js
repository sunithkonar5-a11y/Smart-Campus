/** Admin Courses management controller (add, edit, deactivate). */
let courseRows = [];

async function initCoursesPage() {
  const user = await SC_NAV.initAppPage({ role: 'admin', activePage: 'courses', pageTitle: 'Courses Management' });
  if (!user) { return; }

  await SC_COMMON.loadDepartmentSelect(document.getElementById('course-dept'), 'Select department');
  try {
    const staff = await SC_API.get('/users/staff');
    const facOptions = staff.map(function (s) { return { value: String(s.id), label: s.full_name + ' (' + s.role + ')' }; });
    SC_COMMON.populateSelect(document.getElementById('course-faculty'), facOptions, 'Unassigned');
  } catch (_e) {}

  document.getElementById('add-course-btn').addEventListener('click', openAddCourseModal);
  document.getElementById('course-form').addEventListener('submit', handleCourseSubmit);
  await loadCourses();
}

async function loadCourses() {
  const wrap = document.getElementById('courses-wrap');
  wrap.innerHTML = SC_COMMON.loadingState('Loading courses...');
  try {
    courseRows = await SC_API.get('/courses?include_inactive=true');
    if (courseRows.length === 0) {
      wrap.innerHTML = SC_COMMON.emptyState('bi-book', 'No courses added yet', 'Click "Add Course" to create a course.');
      return;
    }
    let html = '';
    for (let i = 0; i < courseRows.length; i++) {
      const c = courseRows[i];
      const sourceBadge = c.data_source === 'synthetic_demo'
        ? '<span class="sc-badge sc-badge-warning">Synthetic Demo</span>'
        : '<span class="sc-badge sc-badge-success">Operational</span>';
      html += '<tr>' +
        '<td class="font-monospace small fw-semibold">' + SC_COMMON.escapeHtml(c.code) + '</td>' +
        '<td class="fw-semibold">' + SC_COMMON.escapeHtml(c.title) + '</td>' +
        '<td class="small">' + SC_COMMON.escapeHtml(c.department_code) + ' &bull; Sem ' + c.semester + '</td>' +
        '<td class="small">' + SC_COMMON.escapeHtml(c.faculty_name) + '</td>' +
        '<td>' + sourceBadge + '</td>' +
        '<td>' + SC_COMMON.statusBadge(c.is_active ? 'Active' : 'Inactive') + '</td>' +
        '<td class="text-nowrap">' +
          '<button type="button" class="btn btn-sm btn-sc-outline me-1 edit-course-btn" data-id="' + c.id + '">Edit</button>' +
          (c.is_active ? '<button type="button" class="btn btn-sm btn-outline-warning deactivate-course-btn" data-id="' + c.id + '">Deactivate</button>' : '') +
        '</td></tr>';
    }
    wrap.innerHTML = '<div class="table-responsive"><table class="table sc-table"><thead><tr><th>Code</th><th>Title</th><th>Dept / Sem</th><th>Faculty</th><th>Source</th><th>Status</th><th>Actions</th></tr></thead><tbody>' + html + '</tbody></table></div>';

    const editBtns = wrap.querySelectorAll('.edit-course-btn');
    for (let i = 0; i < editBtns.length; i++) { editBtns[i].addEventListener('click', handleEditCourse); }
    const deactBtns = wrap.querySelectorAll('.deactivate-course-btn');
    for (let i = 0; i < deactBtns.length; i++) { deactBtns[i].addEventListener('click', handleDeactivateCourse); }
  } catch (err) {
    wrap.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load courses', err.message);
  }
}

function openAddCourseModal() {
  document.getElementById('course-modal-title').textContent = 'Add Course';
  document.getElementById('course-id').value = '';
  document.getElementById('course-form').reset();
  bootstrap.Modal.getOrCreateInstance(document.getElementById('courseModal')).show();
}

function handleEditCourse(event) {
  const id = Number(event.currentTarget.getAttribute('data-id'));
  let found = null;
  for (let i = 0; i < courseRows.length; i++) { if (courseRows[i].id === id) { found = courseRows[i]; break; } }
  if (!found) { return; }
  document.getElementById('course-modal-title').textContent = 'Edit Course';
  document.getElementById('course-id').value = String(found.id);
  document.getElementById('course-code').value = found.code;
  document.getElementById('course-title').value = found.title;
  document.getElementById('course-sem').value = String(found.semester);
  document.getElementById('course-credits').value = String(found.credits);
  document.getElementById('course-dept').value = String(found.department_id);
  document.getElementById('course-faculty').value = found.faculty_id ? String(found.faculty_id) : '';
  document.getElementById('course-source').value = found.data_source;
  bootstrap.Modal.getOrCreateInstance(document.getElementById('courseModal')).show();
}

async function handleCourseSubmit(event) {
  event.preventDefault();
  const id = document.getElementById('course-id').value.trim();
  const facVal = document.getElementById('course-faculty').value;
  const payload = {
    code: document.getElementById('course-code').value.trim(),
    title: document.getElementById('course-title').value.trim(),
    semester: Number(document.getElementById('course-sem').value),
    credits: Number(document.getElementById('course-credits').value),
    department_id: Number(document.getElementById('course-dept').value),
    faculty_id: facVal ? Number(facVal) : null,
    data_source: document.getElementById('course-source').value
  };
  try {
    if (id) {
      await SC_API.patch('/courses/' + id, payload);
      SC_COMMON.toast('Course updated.', 'success');
    } else {
      await SC_API.post('/courses', payload);
      SC_COMMON.toast('Course created.', 'success');
    }
    const inst = bootstrap.Modal.getInstance(document.getElementById('courseModal'));
    if (inst) { inst.hide(); }
    await loadCourses();
  } catch (err) {
    SC_COMMON.showInlineAlert('courses-alert', err.message, 'danger');
  }
}

async function handleDeactivateCourse(event) {
  const id = event.currentTarget.getAttribute('data-id');
  const ok = await SC_MODAL.confirm({ title: 'Deactivate Course', message: 'Hide this course from active listings while keeping historical records?', confirmText: 'Deactivate', confirmClass: 'btn-warning' });
  if (!ok) { return; }
  try {
    await SC_API.delete('/courses/' + id);
    SC_COMMON.toast('Course deactivated.', 'success');
    await loadCourses();
  } catch (err) {
    SC_COMMON.toast(err.message, 'error');
  }
}

initCoursesPage();
