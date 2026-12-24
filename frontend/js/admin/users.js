/** Admin Users list and Add User controller. */
(async () => {
  const isAdd = window.location.pathname.endsWith('add-user.html');
  const user = await SC_NAV.initAppPage({
    role: 'admin',
    activePage: 'users',
    pageTitle: isAdd ? 'Add User' : 'User Management'
  });
  if (!user) return;

  if (isAdd) {
    const deptEl = document.getElementById('u-dept');
    await SC_COMMON.loadDepartmentSelect(deptEl, 'Select department');
    const toggleBtn = document.getElementById('u-toggle-pass');
    const passInput = document.getElementById('u-password');
    if (toggleBtn && passInput) {
      toggleBtn.addEventListener('click', () => {
        const show = passInput.type === 'password';
        passInput.type = show ? 'text' : 'password';
        toggleBtn.setAttribute('aria-pressed', show ? 'true' : 'false');
        toggleBtn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
        toggleBtn.querySelector('i').className = show ? 'bi bi-eye-slash' : 'bi bi-eye';
      });
    }

    document.getElementById('add-user-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = document.getElementById('u-email').value.trim().toLowerCase();
      document.getElementById('u-email').value = email;
      const submitBtn = document.getElementById('add-user-submit');
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>Creating...';
      }
      try {
        await SC_API.post('/users', {
          full_name: document.getElementById('u-name').value.trim(),
          email,
          password: document.getElementById('u-password').value,
          role: document.getElementById('u-role').value,
          department_id: deptEl.value ? Number(deptEl.value) : null,
          roll_number: document.getElementById('u-roll').value.trim() || null,
          semester: document.getElementById('u-sem').value ? Number(document.getElementById('u-sem').value) : null,
          designation: document.getElementById('u-designation').value.trim() || null,
          phone: document.getElementById('u-phone').value.trim() || null
        });
        SC_COMMON.toast('User account created successfully!', 'success');
        setTimeout(() => { window.location.href = 'users.html'; }, 350);
      } catch (err) {
        SC_COMMON.showInlineAlert('add-user-alert', err.message, 'danger');
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = 'Create User';
        }
      }
    });
    return;
  }

  const roleFilter = document.getElementById('users-role-filter');
  const searchInput = document.getElementById('users-search');

  const loadUsers = async () => {
    const box = document.getElementById('users-table-wrap');
    box.innerHTML = SC_COMMON.loadingState('Loading users...');
    const params = new URLSearchParams({ limit: '100' });
    if (roleFilter.value !== 'All') params.set('role', roleFilter.value);
    if (searchInput.value.trim()) params.set('search', searchInput.value.trim());

    try {
      const data = await SC_API.get(`/users?${params.toString()}`);
      if (!data.items.length) {
        box.innerHTML = SC_COMMON.emptyState('bi-people', 'No matching users found');
        return;
      }
      box.innerHTML = `
        <div class="table-responsive">
          <table class="table sc-table">
            <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Dept</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>
              ${data.items.map((u) => `
                <tr>
                  <td class="fw-semibold">${SC_COMMON.escapeHtml(u.full_name)}</td>
                  <td class="small">${SC_COMMON.escapeHtml(u.email)}</td>
                  <td><span class="sc-badge sc-badge-primary text-capitalize">${SC_COMMON.escapeHtml(u.role)}</span></td>
                  <td class="small">${SC_COMMON.escapeHtml(u.department_code || '—')}</td>
                  <td>${SC_COMMON.statusBadge(u.is_active ? 'Active' : 'Inactive')}</td>
                  <td class="text-nowrap">
                    ${u.id !== user.id ? `
                      <button type="button" class="btn btn-sm ${u.is_active ? 'btn-outline-warning' : 'btn-outline-success'} toggle-active" data-id="${u.id}" data-active="${u.is_active}">
                        ${u.is_active ? 'Deactivate' : 'Activate'}
                      </button>` : '<span class="small text-muted">Current Admin</span>'}
                  </td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>`;

      box.querySelectorAll('.toggle-active').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const id = btn.dataset.id;
          const currentlyActive = btn.dataset.active === 'true';
          const ok = await SC_MODAL.confirm({
            title: currentlyActive ? 'Deactivate Account' : 'Activate Account',
            message: `Are you sure you want to ${currentlyActive ? 'deactivate' : 'reactivate'} this user account?`,
            confirmText: currentlyActive ? 'Deactivate' : 'Activate',
            confirmClass: currentlyActive ? 'btn-warning' : 'btn-success'
          });
          if (!ok) return;
          try {
            await SC_API.patch(`/users/${id}`, { is_active: !currentlyActive });
            SC_COMMON.toast('User status updated.', 'success');
            loadUsers();
          } catch (err) {
            SC_COMMON.toast(err.message, 'error');
          }
        });
      });
    } catch (err) {
      box.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load users', err.message);
    }
  };

  roleFilter.addEventListener('change', loadUsers);
  document.getElementById('users-filter-btn').addEventListener('click', loadUsers);
  await loadUsers();
})();
