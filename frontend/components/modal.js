/** Accessible confirmation modal helper for destructive actions. */
window.SC_MODAL = {
  confirm({ title = 'Confirm Action', message = 'Are you sure you want to proceed?', confirmText = 'Confirm', confirmClass = 'btn-danger' }) {
    return new Promise((resolve) => {
      const id = 'sc-confirm-modal';
      const existing = document.getElementById(id);
      if (existing) existing.remove();

      const wrapper = document.createElement('div');
      wrapper.id = id;
      wrapper.className = 'modal fade';
      wrapper.tabIndex = -1;
      wrapper.setAttribute('role', 'dialog');
      wrapper.setAttribute('aria-modal', 'true');
      wrapper.setAttribute('aria-labelledby', 'sc-confirm-title');
      wrapper.innerHTML = `
        <div class="modal-dialog modal-dialog-centered">
          <div class="modal-content">
            <div class="modal-header">
              <h5 id="sc-confirm-title" class="modal-title fw-bold">${SC_COMMON.escapeHtml(title)}</h5>
              <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
            </div>
            <div class="modal-body text-secondary">${SC_COMMON.escapeHtml(message)}</div>
            <div class="modal-footer">
              <button type="button" class="btn btn-sc-outline" data-bs-dismiss="modal">Cancel</button>
              <button type="button" class="btn ${confirmClass}" id="sc-confirm-ok">${SC_COMMON.escapeHtml(confirmText)}</button>
            </div>
          </div>
        </div>
      `;
      document.body.appendChild(wrapper);

      let confirmed = false;
      const modal = new bootstrap.Modal(wrapper);
      wrapper.querySelector('#sc-confirm-ok').addEventListener('click', () => {
        confirmed = true;
        modal.hide();
      });
      wrapper.addEventListener('hidden.bs.modal', () => {
        wrapper.remove();
        resolve(confirmed);
      });
      modal.show();
    });
  }
};
