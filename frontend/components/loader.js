/** Global page loading overlay helper. */
window.SC_LOADER = {
  show(text = 'Please wait...') {
    this.hide();
    const el = document.createElement('div');
    el.id = 'sc-page-loader';
    el.className = 'sc-page-loader';
    el.innerHTML = `
      <div class="text-center">
        <div class="spinner-border text-primary mb-2" role="status"></div>
        <div class="small fw-semibold text-dark">${SC_COMMON.escapeHtml(text)}</div>
      </div>
    `;
    document.body.appendChild(el);
  },
  hide() {
    const el = document.getElementById('sc-page-loader');
    if (el) el.remove();
  }
};
