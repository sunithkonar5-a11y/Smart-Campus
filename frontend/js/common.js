/** Shared formatting, escaping, toast notifications, and UI helper utilities. */
window.SC_COMMON = {
  rootPrefix() {
    const p = window.location.pathname;
    if (p.includes('/student/') || p.includes('/faculty/') || p.includes('/admin/')) {
      return '../';
    }
    return './';
  },

  escapeHtml(value) {
    if (value === null || value === undefined) return '';
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  },

  formatDate(value, withTime = false) {
    if (!value) return 'TBA';
    const d = new Date(value);
    if (Number.isNaN(d.getTime())) return String(value);
    const opts = { day: '2-digit', month: 'short', year: 'numeric' };
    if (withTime) {
      opts.hour = '2-digit';
      opts.minute = '2-digit';
    }
    return d.toLocaleDateString('en-IN', opts);
  },

  formatFileSize(bytes) {
    if (!bytes || bytes < 1024) return `${bytes || 0} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  },

  getParam(name) {
    return new URLSearchParams(window.location.search).get(name);
  },

  initials(name) {
    if (!name) return 'SC';
    const parts = name.trim().split(/\s+/);
    return parts.slice(0, 2).map((p) => p[0].toUpperCase()).join('');
  },

  statusBadge(status) {
    const s = String(status || '').toLowerCase();
    let cls = 'sc-badge-neutral';
    if (s === 'resolved' || s === 'published' || s === 'active') cls = 'sc-badge-success';
    else if (s === 'in progress' || s === 'assigned' || s === 'under review') cls = 'sc-badge-info';
    else if (s === 'submitted' || s === 'pending' || s === 'draft') cls = 'sc-badge-warning';
    else if (s === 'rejected' || s === 'inactive' || s === 'high') cls = 'sc-badge-danger';
    return `<span class="sc-badge ${cls}">${this.escapeHtml(status)}</span>`;
  },

  toast(message, type = 'info', duration = 4200) {
    let container = document.getElementById('sc-toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'sc-toast-container';
      container.className = 'sc-toast-container';
      container.setAttribute('aria-live', 'polite');
      document.body.appendChild(container);
    }

    const icons = {
      success: 'bi-check-circle-fill text-success',
      error: 'bi-exclamation-triangle-fill text-danger',
      warning: 'bi-exclamation-circle-fill text-warning',
      info: 'bi-info-circle-fill text-primary'
    };

    const el = document.createElement('div');
    el.className = `sc-toast ${type}`;
    el.innerHTML = `
      <i class="bi ${icons[type] || icons.info} fs-5 flex-shrink-0"></i>
      <div class="sc-break-words flex-grow-1">${this.escapeHtml(message)}</div>
      <button type="button" class="sc-toast-close" aria-label="Close notification">&times;</button>
    `;
    el.querySelector('.sc-toast-close').addEventListener('click', () => el.remove());
    container.appendChild(el);

    setTimeout(() => {
      if (el.isConnected) el.remove();
    }, duration);
  },

  showInlineAlert(containerId, message, type = 'danger') {
    const el = typeof containerId === 'string' ? document.getElementById(containerId) : containerId;
    if (!el) return;
    const icon = type === 'success' ? 'bi-check-circle-fill' : type === 'info' ? 'bi-info-circle-fill' : 'bi-exclamation-triangle-fill';
    el.innerHTML = `
      <div class="sc-alert sc-alert-${type}" role="alert">
        <i class="bi ${icon} mt-1 flex-shrink-0"></i>
        <div class="sc-break-words">${this.escapeHtml(message)}</div>
      </div>`;
  },

  emptyState(icon, title, subtitle = '', actionHtml = '') {
    return `
      <div class="sc-empty-state">
        <i class="bi ${icon}"></i>
        <h6 class="fw-bold text-dark mb-1">${this.escapeHtml(title)}</h6>
        ${subtitle ? `<p class="small mb-3">${this.escapeHtml(subtitle)}</p>` : ''}
        ${actionHtml}
      </div>`;
  },

  loadingState(text = 'Loading data...') {
    return `
      <div class="sc-loading-state">
        <div class="spinner-border text-primary spinner-border-sm" role="status"></div>
        <span class="small">${this.escapeHtml(text)}</span>
      </div>`;
  },

  updateCopyrightYears() {
    const year = String(new Date().getFullYear());
    document.querySelectorAll('.sc-year').forEach((el) => {
      el.textContent = year;
    });
  },

  populateSelect(selectEl, items, defaultLabel = 'All') {
    if (!selectEl) return;
    const opts = [];
    if (defaultLabel !== null) {
      opts.push(`<option value="${defaultLabel === 'All' ? 'All' : ''}">${this.escapeHtml(defaultLabel)}</option>`);
    }
    items.forEach((item) => {
      if (typeof item === 'string') {
        opts.push(`<option value="${this.escapeHtml(item)}">${this.escapeHtml(item)}</option>`);
      } else {
        opts.push(`<option value="${this.escapeHtml(item.value)}">${this.escapeHtml(item.label)}</option>`);
      }
    });
    selectEl.innerHTML = opts.join('');
  },

  async loadDepartmentSelect(selectEl, defaultLabel = 'All Departments') {
    if (!selectEl) return [];
    try {
      const depts = await SC_API.get('/departments', { skipAuthRedirect: true });
      const options = depts.map((d) => ({ value: String(d.id), label: `${d.name} (${d.code})` }));
      this.populateSelect(selectEl, options, defaultLabel);
      return depts;
    } catch (_err) {
      return [];
    }
  }
};

document.addEventListener('DOMContentLoaded', () => {
  SC_COMMON.updateCopyrightYears();
});
