/** Admin Sports Results page controller: add, edit, and delete match results. */

// Keep the latest list in memory so Edit buttons can pre-fill the modal form.
let sportsResultRows = [];

// Main setup function run when the page loads.
async function initSportsResultsPage() {
  const user = await SC_NAV.initAppPage({
    role: 'admin',
    activePage: 'sports-results',
    pageTitle: 'Sports Results'
  });
  if (!user) {
    return;
  }

  const addButton = document.getElementById('add-sport-btn');
  const form = document.getElementById('sports-result-form');

  addButton.addEventListener('click', openAddSportsModal);
  form.addEventListener('submit', handleSportsFormSubmit);

  await loadSportsResults();
}

// Fetch all rows from GET /api/sports-results and draw the HTML table.
async function loadSportsResults() {
  const container = document.getElementById('sports-results-wrap');
  const countLabel = document.getElementById('sports-results-count');
  container.innerHTML = SC_COMMON.loadingState('Loading sports results...');

  try {
    const rows = await SC_API.get('/sports-results');
    sportsResultRows = rows;
    countLabel.textContent = rows.length + ' result' + (rows.length === 1 ? '' : 's');

    if (rows.length === 0) {
      container.innerHTML = SC_COMMON.emptyState(
        'bi-trophy',
        'No sports results recorded yet',
        'Click "Add Sports Result" to add a verified match outcome.'
      );
      return;
    }

    let rowsHtml = '';
    for (let i = 0; i < rows.length; i++) {
      const item = rows[i];
      rowsHtml +=
        '<tr>' +
        '<td class="fw-semibold">' + SC_COMMON.escapeHtml(item.game) + '</td>' +
        '<td class="small sc-break-words">' + SC_COMMON.escapeHtml(item.result) + '</td>' +
        '<td class="small text-muted text-nowrap">' + SC_COMMON.formatDate(item.match_date) + '</td>' +
        '<td class="text-nowrap">' +
        '<button type="button" class="btn btn-sm btn-sc-outline me-1 edit-sport-btn" data-id="' + item.id + '">Edit</button>' +
        '<button type="button" class="btn btn-sm btn-outline-danger delete-sport-btn" data-id="' + item.id + '">Delete</button>' +
        '</td>' +
        '</tr>';
    }

    container.innerHTML =
      '<div class="table-responsive">' +
      '<table class="table sc-table">' +
      '<thead><tr><th>Game</th><th>Result</th><th>Match Date</th><th>Actions</th></tr></thead>' +
      '<tbody>' + rowsHtml + '</tbody>' +
      '</table>' +
      '</div>';

    const editButtons = container.querySelectorAll('.edit-sport-btn');
    for (let i = 0; i < editButtons.length; i++) {
      editButtons[i].addEventListener('click', handleEditSportClick);
    }

    const deleteButtons = container.querySelectorAll('.delete-sport-btn');
    for (let i = 0; i < deleteButtons.length; i++) {
      deleteButtons[i].addEventListener('click', handleDeleteSportClick);
    }
  } catch (error) {
    container.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load sports results', error.message);
  }
}

// Open the modal with blank inputs to create a new match result.
function openAddSportsModal() {
  document.getElementById('sports-modal-title').textContent = 'Add Sports Result';
  document.getElementById('sport-id').value = '';
  document.getElementById('sport-game').value = '';
  document.getElementById('sport-result').value = '';
  document.getElementById('sport-date').value = '';

  const modalElement = document.getElementById('sportsResultModal');
  const modalInstance = bootstrap.Modal.getOrCreateInstance(modalElement);
  modalInstance.show();
}

// Fill the modal inputs with the selected row so the admin can edit it.
function handleEditSportClick(event) {
  const clickedId = Number(event.currentTarget.getAttribute('data-id'));
  let selectedItem = null;
  for (let i = 0; i < sportsResultRows.length; i++) {
    if (sportsResultRows[i].id === clickedId) {
      selectedItem = sportsResultRows[i];
      break;
    }
  }
  if (!selectedItem) {
    return;
  }

  document.getElementById('sports-modal-title').textContent = 'Edit Sports Result';
  document.getElementById('sport-id').value = String(selectedItem.id);
  document.getElementById('sport-game').value = selectedItem.game;
  document.getElementById('sport-result').value = selectedItem.result;
  document.getElementById('sport-date').value = selectedItem.match_date;

  const modalElement = document.getElementById('sportsResultModal');
  const modalInstance = bootstrap.Modal.getOrCreateInstance(modalElement);
  modalInstance.show();
}

// Save either a new result (POST) or an edited result (PATCH).
async function handleSportsFormSubmit(event) {
  event.preventDefault();

  const existingId = document.getElementById('sport-id').value.trim();
  const payload = {
    game: document.getElementById('sport-game').value.trim(),
    result: document.getElementById('sport-result').value.trim(),
    match_date: document.getElementById('sport-date').value
  };

  try {
    if (existingId) {
      await SC_API.patch('/sports-results/' + existingId, payload);
      SC_COMMON.toast('Sports result updated.', 'success');
    } else {
      await SC_API.post('/sports-results', payload);
      SC_COMMON.toast('Sports result added.', 'success');
    }

    const modalElement = document.getElementById('sportsResultModal');
    const modalInstance = bootstrap.Modal.getInstance(modalElement);
    if (modalInstance) {
      modalInstance.hide();
    }
    await loadSportsResults();
  } catch (error) {
    SC_COMMON.showInlineAlert('sports-results-alert', error.message, 'danger');
    SC_COMMON.toast(error.message, 'error');
  }
}

// Confirm deletion and call DELETE /api/sports-results/{id}.
async function handleDeleteSportClick(event) {
  const targetId = event.currentTarget.getAttribute('data-id');
  const confirmed = await SC_MODAL.confirm({
    title: 'Delete Sports Result',
    message: 'Are you sure you want to permanently delete this match result?',
    confirmText: 'Delete'
  });
  if (!confirmed) {
    return;
  }

  try {
    await SC_API.delete('/sports-results/' + targetId);
    SC_COMMON.toast('Sports result deleted.', 'success');
    await loadSportsResults();
  } catch (error) {
    SC_COMMON.toast(error.message, 'error');
  }
}

// Start the page controller when the script finishes loading.
initSportsResultsPage();
