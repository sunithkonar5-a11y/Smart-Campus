/** Slide-down notification center panel component. */
window.SC_NOTIF_PANEL = {
  render() {
    if (document.getElementById('sc-notif-panel')) return;
    const panel = document.createElement('section');
    panel.id = 'sc-notif-panel';
    panel.className = 'sc-notif-panel';
    panel.setAttribute('aria-label', 'Notifications');
    panel.innerHTML = `
      <div class="d-flex align-items-center justify-content-between px-3 py-2 border-bottom">
        <strong class="small">Notifications</strong>
        <button type="button" id="sc-notif-mark-all" class="btn btn-link btn-sm p-0 text-decoration-none">Mark all read</button>
      </div>
      <div id="sc-notif-list" class="sc-notif-list">
        ${SC_COMMON.loadingState('Loading notifications...')}
      </div>
    `;
    document.body.appendChild(panel);

    document.getElementById('sc-notif-mark-all').addEventListener('click', () => {
      SC_NOTIFICATIONS.markAllRead();
    });

    document.addEventListener('click', (e) => {
      if (!panel.contains(e.target) && !e.target.closest('#sc-notif-btn')) {
        panel.classList.remove('show');
        const btn = document.getElementById('sc-notif-btn');
        if (btn) btn.setAttribute('aria-expanded', 'false');
      }
    });
  }
};
