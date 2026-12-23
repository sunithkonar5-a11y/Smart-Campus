/** Shared footer component with clickable phone, email, working links, and dynamic year. */
window.SC_FOOTER = {
  renderAppFooter() {
    const slot = document.getElementById('sc-footer-slot');
    if (!slot) return;
    slot.innerHTML = `
      <footer class="sc-app-footer">
        <div>&copy; <span class="sc-year">${new Date().getFullYear()}</span> <strong>SmartCampus</strong> &mdash; JIS College of Engineering, IT Dept.</div>
        <div class="d-flex flex-wrap gap-3">
          <a href="tel:${SC_CONFIG.CONTACT_PHONE_TEL}" class="text-decoration-none text-secondary">
            <i class="bi bi-telephone me-1"></i>${SC_CONFIG.CONTACT_PHONE_DISPLAY}
          </a>
          <a href="mailto:${SC_CONFIG.CONTACT_EMAIL}" class="text-decoration-none text-secondary">
            <i class="bi bi-envelope me-1"></i>${SC_CONFIG.CONTACT_EMAIL}
          </a>
        </div>
      </footer>
    `;
  },

  renderPublicFooter() {
    const slot = document.getElementById('sc-public-footer-slot');
    if (!slot) return;
    const prefix = SC_COMMON.rootPrefix();
    slot.innerHTML = `
      <footer class="sc-footer">
        <div class="sc-container">
          <div class="row g-4">
            <div class="col-12 col-md-5">
              <a href="${prefix}index.html" class="sc-link-brand text-white mb-3 d-inline-flex">
                <img src="${prefix}assets/images/logo.svg" alt="SmartCampus Logo">
                <span>SmartCampus</span>
              </a>
              <p class="small mb-2" style="max-width:360px;">
                One Campus. One Platform. Smarter Experiences. Centralized digital campus communication
                and verified AI assistance for JIS College of Engineering.
              </p>
              <p class="small text-secondary mb-0">Block A, Phase III, Kalyani, Nadia, West Bengal 741235</p>
            </div>
            <div class="col-6 col-md-2">
              <h6>Platform</h6>
              <ul class="list-unstyled d-grid gap-2 mb-0">
                <li><a href="${prefix}index.html#features">Features</a></li>
                <li><a href="${prefix}index.html#roles">Portals</a></li>
                <li><a href="${prefix}index.html#assistant">AI Assistant</a></li>
              </ul>
            </div>
            <div class="col-6 col-md-2">
              <h6>Account</h6>
              <ul class="list-unstyled d-grid gap-2 mb-0">
                <li><a href="${prefix}login.html">Sign In</a></li>
                <li><a href="${prefix}register.html">Register</a></li>
                <li><a href="${prefix}forgot-password.html">Reset Password</a></li>
              </ul>
            </div>
            <div class="col-12 col-md-3">
              <h6>Contact Campus Desk</h6>
              <ul class="list-unstyled d-grid gap-2 mb-0">
                <li>
                  <a href="tel:${SC_CONFIG.CONTACT_PHONE_TEL}">
                    <i class="bi bi-telephone-fill me-2 text-primary"></i>${SC_CONFIG.CONTACT_PHONE_DISPLAY}
                  </a>
                </li>
                <li>
                  <a href="mailto:${SC_CONFIG.CONTACT_EMAIL}">
                    <i class="bi bi-envelope-fill me-2 text-primary"></i>${SC_CONFIG.CONTACT_EMAIL}
                  </a>
                </li>
              </ul>
            </div>
          </div>
          <div class="sc-footer-bottom d-flex flex-wrap justify-content-between gap-2">
            <div>&copy; <span class="sc-year">${new Date().getFullYear()}</span> SmartCampus &mdash; JIS College of Engineering (Department of Information Technology).</div>
            <div>Team: Suman Jana &bull; Sunith Konar &bull; Supratik Sinha &bull; Surya Shekhar Bose</div>
          </div>
        </div>
      </footer>
    `;
  }
};
