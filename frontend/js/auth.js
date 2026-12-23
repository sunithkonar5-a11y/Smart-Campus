/** Authentication state, login/logout helpers, and role-based route protection. */
window.SC_AUTH = {
  getUser() {
    try {
      const raw = localStorage.getItem(SC_CONFIG.USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (_e) {
      return null;
    }
  },

  setSession(token, user) {
    localStorage.setItem(SC_CONFIG.TOKEN_KEY, token);
    localStorage.setItem(SC_CONFIG.USER_KEY, JSON.stringify(user));
  },

  clearSession() {
    localStorage.removeItem(SC_CONFIG.TOKEN_KEY);
    localStorage.removeItem(SC_CONFIG.USER_KEY);
  },

  dashboardPathForRole(role) {
    const prefix = SC_COMMON.rootPrefix();
    if (role === 'admin') return `${prefix}admin/dashboard.html`;
    if (role === 'faculty') return `${prefix}faculty/dashboard.html`;
    return `${prefix}student/dashboard.html`;
  },

  async requireAuth(allowedRoles = []) {
    const token = SC_API.getToken();
    const prefix = SC_COMMON.rootPrefix();
    if (!token) {
      window.location.href = `${prefix}login.html`;
      return null;
    }
    try {
      const user = await SC_API.get('/auth/me');
      localStorage.setItem(SC_CONFIG.USER_KEY, JSON.stringify(user));
      if (allowedRoles.length > 0 && !allowedRoles.includes(user.role)) {
        SC_COMMON.toast('Redirecting to your authorized dashboard.', 'warning');
        window.location.href = this.dashboardPathForRole(user.role);
        return null;
      }
      return user;
    } catch (_err) {
      this.clearSession();
      window.location.href = `${prefix}login.html?reason=session_expired`;
      return null;
    }
  },

  async logout() {
    try {
      if (SC_API.getToken()) {
        await SC_API.post('/auth/logout', null, { skipAuthRedirect: true });
      }
    } catch (_e) {
      // Clear local session regardless of server response
    }
    this.clearSession();
    window.location.href = `${SC_COMMON.rootPrefix()}login.html?logged_out=1`;
  }
};
