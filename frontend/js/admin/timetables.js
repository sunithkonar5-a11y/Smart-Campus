/** Admin Timetables management controller (add, edit, deactivate). */
let slotRows = [];

async function initTimetablesPage() {
  const user = await SC_NAV.initAppPage({ role: 'admin', activePage: 'timetables', pageTitle: 'Timetable Management' });
  if (!user) { return; }

  try {
    const courses = await SC_API.get('/courses');
    const opts = courses.map(function (c) { return { value: String(c.id), label: c.code + ' — ' + c.title }; });
    SC_COMMON.populateSelect(document.getElementById('slot-course'), opts, 'Select course');
  } catch (_e) {}

  document.getElementById('add-slot-btn').addEventListener('click', openAddSlotModal);
  document.getElementById('slot-form').addEventListener('submit', handleSlotSubmit);
  await loadSlots();
}

async function loadSlots() {
  const wrap = document.getElementById('timetable-wrap');
  wrap.innerHTML = SC_COMMON.loadingState('Loading timetable...');
  try {
    slotRows = await SC_API.get('/timetable?include_inactive=true');
    if (slotRows.length === 0) {
      wrap.innerHTML = SC_COMMON.emptyState('bi-clock-history', 'No timetable slots yet', 'Click "Add Slot" to schedule classes.');
      return;
    }
    let html = '';
    for (let i = 0; i < slotRows.length; i++) {
      const s = slotRows[i];
      const sourceBadge = s.data_source === 'synthetic_demo'
        ? '<span class="sc-badge sc-badge-warning">Synthetic Demo</span>'
        : '<span class="sc-badge sc-badge-success">Operational</span>';
      html += '<tr>' +
        '<td class="fw-semibold">' + SC_COMMON.escapeHtml(s.day_of_week) + '</td>' +
        '<td class="small text-nowrap">' + SC_COMMON.escapeHtml(s.start_time) + (s.end_time ? ' - ' + SC_COMMON.escapeHtml(s.end_time) : '') + '</td>' +
        '<td><div class="fw-semibold small">' + SC_COMMON.escapeHtml(s.course_code) + '</div><div class="small text-muted">' + SC_COMMON.escapeHtml(s.course_title) + '</div></td>' +
        '<td class="small">' + SC_COMMON.escapeHtml(s.room) + '</td>' +
        '<td>' + sourceBadge + '</td>' +
        '<td>' + SC_COMMON.statusBadge(s.is_active ? 'Active' : 'Inactive') + '</td>' +
        '<td class="text-nowrap">' +
          '<button type="button" class="btn btn-sm btn-sc-outline me-1 edit-slot-btn" data-id="' + s.id + '">Edit</button>' +
          (s.is_active ? '<button type="button" class="btn btn-sm btn-outline-warning deact-slot-btn" data-id="' + s.id + '">Deactivate</button>' : '') +
        '</td></tr>';
    }
    wrap.innerHTML = '<div class="table-responsive"><table class="table sc-table"><thead><tr><th>Day</th><th>Time</th><th>Course</th><th>Room</th><th>Source</th><th>Status</th><th>Actions</th></tr></thead><tbody>' + html + '</tbody></table></div>';

    const editBtns = wrap.querySelectorAll('.edit-slot-btn');
    for (let i = 0; i < editBtns.length; i++) { editBtns[i].addEventListener('click', handleEditSlot); }
    const deactBtns = wrap.querySelectorAll('.deact-slot-btn');
    for (let i = 0; i < deactBtns.length; i++) { deactBtns[i].addEventListener('click', handleDeactivateSlot); }
  } catch (err) {
    wrap.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load timetable', err.message);
  }
}

function openAddSlotModal() {
  document.getElementById('slot-modal-title').textContent = 'Add Timetable Slot';
  document.getElementById('slot-id').value = '';
  document.getElementById('slot-form').reset();
  bootstrap.Modal.getOrCreateInstance(document.getElementById('slotModal')).show();
}

function handleEditSlot(event) {
  const id = Number(event.currentTarget.getAttribute('data-id'));
  let found = null;
  for (let i = 0; i < slotRows.length; i++) { if (slotRows[i].id === id) { found = slotRows[i]; break; } }
  if (!found) { return; }
  document.getElementById('slot-modal-title').textContent = 'Edit Timetable Slot';
  document.getElementById('slot-id').value = String(found.id);
  document.getElementById('slot-course').value = String(found.course_id);
  document.getElementById('slot-day').value = found.day_of_week;
  document.getElementById('slot-room').value = found.room;
  document.getElementById('slot-start').value = found.start_time;
  document.getElementById('slot-end').value = found.end_time || '';
  document.getElementById('slot-source').value = found.data_source;
  bootstrap.Modal.getOrCreateInstance(document.getElementById('slotModal')).show();
}

async function handleSlotSubmit(event) {
  event.preventDefault();
  const id = document.getElementById('slot-id').value.trim();
  const payload = {
    course_id: Number(document.getElementById('slot-course').value),
    day_of_week: document.getElementById('slot-day').value,
    room: document.getElementById('slot-room').value.trim(),
    start_time: document.getElementById('slot-start').value,
    end_time: document.getElementById('slot-end').value,
    data_source: document.getElementById('slot-source').value
  };
  try {
    if (id) {
      await SC_API.patch('/timetable/' + id, payload);
      SC_COMMON.toast('Timetable slot updated.', 'success');
    } else {
      await SC_API.post('/timetable', payload);
      SC_COMMON.toast('Timetable slot added.', 'success');
    }
    const inst = bootstrap.Modal.getInstance(document.getElementById('slotModal'));
    if (inst) { inst.hide(); }
    await loadSlots();
  } catch (err) {
    SC_COMMON.showInlineAlert('timetable-alert', err.message, 'danger');
  }
}

async function handleDeactivateSlot(event) {
  const id = event.currentTarget.getAttribute('data-id');
  const ok = await SC_MODAL.confirm({ title: 'Deactivate Slot', message: 'Remove this slot from active timetables?', confirmText: 'Deactivate', confirmClass: 'btn-warning' });
  if (!ok) { return; }
  try {
    await SC_API.delete('/timetable/' + id);
    SC_COMMON.toast('Timetable slot deactivated.', 'success');
    await loadSlots();
  } catch (err) {
    SC_COMMON.toast(err.message, 'error');
  }
}

initTimetablesPage();
