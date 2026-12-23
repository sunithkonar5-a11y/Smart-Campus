/** SmartCampus Fetch API wrapper with JWT auth & clean error handling. */
window.SC_API = {
  getToken() {
    return localStorage.getItem(SC_CONFIG.TOKEN_KEY) || '';
  },

  async request(path, options = {}) {
    const token = this.getToken();
    const isFormData = options.body instanceof FormData;
    const headers = Object.assign({}, options.headers || {});
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
    if (!isFormData && options.body && typeof options.body !== 'string') {
      headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(options.body);
    }

    let response;
    try {
      response = await fetch(`${SC_CONFIG.API_BASE}${path}`, {
        method: options.method || 'GET',
        headers,
        body: options.body
      });
    } catch (_networkErr) {
      throw new Error('Unable to reach the SmartCampus server. Please verify the backend is running.');
    }

    if (response.status === 401 && !options.skipAuthRedirect) {
      localStorage.removeItem(SC_CONFIG.TOKEN_KEY);
      localStorage.removeItem(SC_CONFIG.USER_KEY);
      if (!window.location.pathname.endsWith('/login.html') && !window.location.pathname.endsWith('/register.html')) {
        window.location.href = SC_COMMON.rootPrefix() + 'login.html?reason=session_expired';
      }
    }

    const contentType = response.headers.get('content-type') || '';
    let data = null;
    if (contentType.includes('application/json')) {
      data = await response.json();
    } else if (!response.ok) {
      data = { detail: await response.text() };
    }

    if (!response.ok) {
      let msg = 'Something went wrong. Please try again.';
      if (data && data.detail) {
        if (typeof data.detail === 'string') {
          msg = data.detail;
        } else if (Array.isArray(data.detail) && data.detail.length > 0) {
          msg = data.detail[0].msg || msg;
        }
      }
      const err = new Error(msg);
      err.status = response.status;
      throw err;
    }

    return data;
  },

  get(path, opts = {}) {
    return this.request(path, Object.assign({ method: 'GET' }, opts));
  },
  post(path, body, opts = {}) {
    return this.request(path, Object.assign({ method: 'POST', body }, opts));
  },
  patch(path, body, opts = {}) {
    return this.request(path, Object.assign({ method: 'PATCH', body }, opts));
  },
  put(path, body, opts = {}) {
    return this.request(path, Object.assign({ method: 'PUT', body }, opts));
  },
  delete(path, opts = {}) {
    return this.request(path, Object.assign({ method: 'DELETE' }, opts));
  },

  async downloadFile(path, fallbackFilename = 'download') {
    const token = this.getToken();
    const res = await fetch(`${SC_CONFIG.API_BASE}${path}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {}
    });
    if (!res.ok) {
      let errMsg = 'Unable to download file.';
      try {
        const json = await res.json();
        errMsg = json.detail || errMsg;
      } catch (_e) {}
      throw new Error(errMsg);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    const disp = res.headers.get('content-disposition') || '';
    const match = disp.match(/filename="?([^"]+)"?/i);
    a.download = match ? match[1] : fallbackFilename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }
};
