/** Notification badge and drawer data loader. */
window.SC_NOTIFICATIONS = {
  items: [],

  async refreshBadge() {
    const dot = document.getElementById('sc-notif-count');
    if (!dot || !SC_API.getToken()) return;
    try {
      const list = await SC_API.get('/notifications?limit=25', { skipAuthRedirect: true });
      this.items = list;
      const unread = list.filter((n) => !n.is_read).length;
      if (unread > 0) {
        dot.textContent = unread > 9 ? '9+' : String(unread);
        dot.classList.remove('d-none');
      } else {
        dot.classList.add('d-none');
      }
      this.renderPanel();
    } catch (_err) {
      // Silently ignore badge refresh failures
    }
  },

  renderPanel() {
    const container = document.getElementById('sc-notif-list');
    if (!container) return;
    if (!this.items.length) {
      container.innerHTML = SC_COMMON.emptyState('bi-bell-slash', 'No notifications', 'You are all caught up.');
      return;
    }
    container.innerHTML = this.items.map((n) => `
      <div class="sc-notif-item ${n.is_read ? '' : 'unread'}" data-id="${n.id}" data-link="${SC_COMMON.escapeHtml(n.link || '')}">
        <div class="d-flex justify-content-between align-items-start gap-2 mb-1">
          <strong class="small sc-break-words">${SC_COMMON.escapeHtml(n.title)}</strong>
          ${n.is_read ? '' : '<span class="badge bg-primary rounded-pill" style="font-size:0.62rem;">New</span>'}
        </div>
        <div class="small text-secondary mb-1 sc-break-words">${SC_COMMON.escapeHtml(n.message)}</div>
        <div class="text-muted" style="font-size:0.74rem;">
          ${SC_COMMON.escapeHtml(n.category)} &bull; ${SC_COMMON.formatDate(n.created_at, true)}
        </div>
      </div>
    `).join('');

    container.querySelectorAll('.sc-notif-item').forEach((item) => {
      item.addEventListener('click', async () => {
        const id = item.dataset.id;
        const link = item.dataset.link;
        try {
          await SC_API.patch(`/notifications/${id}/read`);
          await this.refreshBadge();
        } catch (_e) {}
        if (link && !link.startsWith('http')) {
          window.location.href = link;
        }
      });
    });
  },

  async markAllRead() {
    try {
      await SC_API.patch('/notifications/read-all');
      SC_COMMON.toast('All notifications marked as read.', 'success');
      await this.refreshBadge();
    } catch (err) {
      SC_COMMON.toast(err.message, 'error');
    }
  }
};
