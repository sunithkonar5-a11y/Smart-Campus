/** Admin Library Books management controller (add, edit, deactivate). */
let bookRows = [];

async function initBooksPage() {
  const user = await SC_NAV.initAppPage({ role: 'admin', activePage: 'books', pageTitle: 'Library Books' });
  if (!user) { return; }

  document.getElementById('add-book-btn').addEventListener('click', openAddBookModal);
  document.getElementById('book-form').addEventListener('submit', handleBookSubmit);
  await loadBooks();
}

async function loadBooks() {
  const wrap = document.getElementById('books-wrap');
  wrap.innerHTML = SC_COMMON.loadingState('Loading library catalog...');
  try {
    bookRows = await SC_API.get('/books?include_inactive=true');
    if (bookRows.length === 0) {
      wrap.innerHTML = SC_COMMON.emptyState('bi-journal-richtext', 'No library books added yet', 'Click "Add Book" to register books.');
      return;
    }
    let html = '';
    for (let i = 0; i < bookRows.length; i++) {
      const b = bookRows[i];
      const sourceBadge = b.data_source === 'synthetic_demo'
        ? '<span class="sc-badge sc-badge-warning">Synthetic Demo</span>'
        : '<span class="sc-badge sc-badge-success">Operational</span>';
      html += '<tr>' +
        '<td><div class="fw-semibold">' + SC_COMMON.escapeHtml(b.title) + '</div><div class="small text-muted">' + SC_COMMON.escapeHtml(b.author || '—') + '</div></td>' +
        '<td class="small">' + SC_COMMON.escapeHtml(b.category) + '</td>' +
        '<td class="small fw-semibold">' + b.available_copies + ' / ' + b.total_copies + '</td>' +
        '<td>' + sourceBadge + '</td>' +
        '<td>' + SC_COMMON.statusBadge(b.is_active ? 'Active' : 'Inactive') + '</td>' +
        '<td class="text-nowrap">' +
          '<button type="button" class="btn btn-sm btn-sc-outline me-1 edit-book-btn" data-id="' + b.id + '">Edit</button>' +
          (b.is_active ? '<button type="button" class="btn btn-sm btn-outline-warning deact-book-btn" data-id="' + b.id + '">Deactivate</button>' : '') +
        '</td></tr>';
    }
    wrap.innerHTML = '<div class="table-responsive"><table class="table sc-table"><thead><tr><th>Title / Author</th><th>Category</th><th>Available</th><th>Source</th><th>Status</th><th>Actions</th></tr></thead><tbody>' + html + '</tbody></table></div>';

    const editBtns = wrap.querySelectorAll('.edit-book-btn');
    for (let i = 0; i < editBtns.length; i++) { editBtns[i].addEventListener('click', handleEditBook); }
    const deactBtns = wrap.querySelectorAll('.deact-book-btn');
    for (let i = 0; i < deactBtns.length; i++) { deactBtns[i].addEventListener('click', handleDeactivateBook); }
  } catch (err) {
    wrap.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load books', err.message);
  }
}

function openAddBookModal() {
  document.getElementById('book-modal-title').textContent = 'Add Book';
  document.getElementById('book-id').value = '';
  document.getElementById('book-form').reset();
  bootstrap.Modal.getOrCreateInstance(document.getElementById('bookModal')).show();
}

function handleEditBook(event) {
  const id = Number(event.currentTarget.getAttribute('data-id'));
  let found = null;
  for (let i = 0; i < bookRows.length; i++) { if (bookRows[i].id === id) { found = bookRows[i]; break; } }
  if (!found) { return; }
  document.getElementById('book-modal-title').textContent = 'Edit Book';
  document.getElementById('book-id').value = String(found.id);
  document.getElementById('book-title').value = found.title;
  document.getElementById('book-author').value = found.author || '';
  document.getElementById('book-copies').value = String(found.total_copies);
  document.getElementById('book-cat').value = found.category;
  document.getElementById('book-source').value = found.data_source;
  bootstrap.Modal.getOrCreateInstance(document.getElementById('bookModal')).show();
}

async function handleBookSubmit(event) {
  event.preventDefault();
  const id = document.getElementById('book-id').value.trim();
  const payload = {
    title: document.getElementById('book-title').value.trim(),
    author: document.getElementById('book-author').value.trim(),
    total_copies: Number(document.getElementById('book-copies').value),
    category: document.getElementById('book-cat').value.trim() || 'General',
    data_source: document.getElementById('book-source').value
  };
  try {
    if (id) {
      await SC_API.patch('/books/' + id, payload);
      SC_COMMON.toast('Book updated.', 'success');
    } else {
      await SC_API.post('/books', payload);
      SC_COMMON.toast('Book added to catalog.', 'success');
    }
    const inst = bootstrap.Modal.getInstance(document.getElementById('bookModal'));
    if (inst) { inst.hide(); }
    await loadBooks();
  } catch (err) {
    SC_COMMON.showInlineAlert('books-alert', err.message, 'danger');
  }
}

async function handleDeactivateBook(event) {
  const id = event.currentTarget.getAttribute('data-id');
  const ok = await SC_MODAL.confirm({ title: 'Deactivate Book', message: 'Hide this book from active catalog searches?', confirmText: 'Deactivate', confirmClass: 'btn-warning' });
  if (!ok) { return; }
  try {
    await SC_API.delete('/books/' + id);
    SC_COMMON.toast('Book deactivated.', 'success');
    await loadBooks();
  } catch (err) {
    SC_COMMON.toast(err.message, 'error');
  }
}

initBooksPage();
