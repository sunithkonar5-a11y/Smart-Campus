/** Shared Student/Faculty Profile management controller. */
(async () => {
  const isFaculty = window.location.pathname.includes('/faculty/');
  const user = await SC_NAV.initAppPage({
    role: isFaculty ? 'faculty' : 'student',
    activePage: 'profile',
    pageTitle: 'My Profile'
  });
  if (!user) return;

  const deptSelect = document.getElementById('prof-dept');
  await SC_COMMON.loadDepartmentSelect(deptSelect, 'Select department');

  document.getElementById('prof-avatar').textContent = SC_COMMON.initials(user.full_name);
  document.getElementById('prof-display-name').textContent = user.full_name;
  document.getElementById('prof-display-role').textContent = `${user.role.toUpperCase()} • ${user.email}`;
  document.getElementById('prof-name').value = user.full_name || '';
  document.getElementById('prof-email').value = user.email || '';
  document.getElementById('prof-phone').value = user.phone || '';
  if (user.department_id) deptSelect.value = String(user.department_id);
  const semEl = document.getElementById('prof-semester');
  if (semEl && user.semester) semEl.value = String(user.semester);
  const rollEl = document.getElementById('prof-roll');
  if (rollEl) rollEl.value = user.roll_number || user.designation || 'N/A';

  document.getElementById('profile-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      full_name: document.getElementById('prof-name').value.trim(),
      phone: document.getElementById('prof-phone').value.trim() || null,
      department_id: deptSelect.value ? Number(deptSelect.value) : null
    };
    if (semEl && !isFaculty && semEl.value) {
      payload.semester = Number(semEl.value);
    }
    const currPass = document.getElementById('prof-current-pass').value;
    const newPass = document.getElementById('prof-new-pass').value;
    if (newPass) {
      if (!currPass) {
        SC_COMMON.showInlineAlert('profile-alert', 'Please enter your current password to set a new password.', 'danger');
        return;
      }
      payload.current_password = currPass;
      payload.new_password = newPass;
    }

    try {
      const updated = await SC_API.patch('/users/me', payload);
      localStorage.setItem(SC_CONFIG.USER_KEY, JSON.stringify(updated));
      document.getElementById('prof-display-name').textContent = updated.full_name;
      document.getElementById('prof-avatar').textContent = SC_COMMON.initials(updated.full_name);
      document.getElementById('prof-current-pass').value = '';
      document.getElementById('prof-new-pass').value = '';
      SC_COMMON.showInlineAlert('profile-alert', 'Your profile has been updated.', 'success');
      SC_COMMON.toast('Profile saved successfully!', 'success');
    } catch (err) {
      SC_COMMON.showInlineAlert('profile-alert', err.message, 'danger');
    }
  });
})();
