/** Admin College Info page controller: add, edit, and delete verified college facts. */

// Store the current list of rows so Edit buttons can look up values by id.
let collegeInfoRows = [];

// Entry point function using async/await so we can wait for API calls cleanly.
async function initCollegeInfoPage() {
  // Check that the logged-in user is an admin and build the sidebar and top bar.
  const user = await SC_NAV.initAppPage({
    role: 'admin',
    activePage: 'college-info',
    pageTitle: 'College Info'
  });
  if (!user) {
    return;
  }

  // Grab DOM elements once by their HTML id attributes.
  const addButton = document.getElementById('add-info-btn');
  const form = document.getElementById('college-info-form');

  // Attach click and submit listeners using named functions.
  addButton.addEventListener('click', openAddCollegeInfoModal);
  form.addEventListener('submit', handleCollegeInfoSubmit);

  // Load existing rows from the backend API.
  await loadCollegeInfoRows();
}

// Fetch all college_info rows from GET /api/college-info and render them in a table.
async function loadCollegeInfoRows() {
  const container = document.getElementById('college-info-wrap');
  const countLabel = document.getElementById('college-info-count');
  container.innerHTML = SC_COMMON.loadingState('Loading college info...');

  try {
    const rows = await SC_API.get('/college-info');
    collegeInfoRows = rows;
    countLabel.textContent = rows.length + ' fact' + (rows.length === 1 ? '' : 's');

    if (rows.length === 0) {
      container.innerHTML = SC_COMMON.emptyState(
        'bi-info-circle',
        'No college info added yet',
        'Click "Add College Info" to store verified campus facts.'
      );
      return;
    }

    // Build table rows using a regular for-loop so the code is easy to read.
    let rowsHtml = '';
    for (let i = 0; i < rows.length; i++) {
      const item = rows[i];
      rowsHtml +=
        '<tr>' +
        '<td class="fw-semibold text-nowrap">' + SC_COMMON.escapeHtml(item.topic) + '</td>' +
        '<td class="small sc-break-words">' + SC_COMMON.escapeHtml(item.details) + '</td>' +
        '<td class="small text-muted text-nowrap">' + SC_COMMON.formatDate(item.updated_at, true) + '</td>' +
        '<td class="text-nowrap">' +
        '<button type="button" class="btn btn-sm btn-sc-outline me-1 edit-info-btn" data-id="' + item.id + '">Edit</button>' +
        '<button type="button" class="btn btn-sm btn-outline-danger delete-info-btn" data-id="' + item.id + '">Delete</button>' +
        '</td>' +
        '</tr>';
    }

    container.innerHTML =
      '<div class="table-responsive">' +
      '<table class="table sc-table">' +
      '<thead><tr><th>Topic</th><th>Details</th><th>Last Updated</th><th>Actions</th></tr></thead>' +
      '<tbody>' + rowsHtml + '</tbody>' +
      '</table>' +
      '</div>';

    // Connect Edit buttons to their click handler.
    const editButtons = container.querySelectorAll('.edit-info-btn');
    for (let i = 0; i < editButtons.length; i++) {
      editButtons[i].addEventListener('click', handleEditButtonClick);
    }

    // Connect Delete buttons to their click handler.
    const deleteButtons = container.querySelectorAll('.delete-info-btn');
    for (let i = 0; i < deleteButtons.length; i++) {
      deleteButtons[i].addEventListener('click', handleDeleteButtonClick);
    }
  } catch (error) {
    container.innerHTML = SC_COMMON.emptyState('bi-exclamation-triangle', 'Failed to load college info', error.message);
  }
}

// Clear the modal fields and open it for adding a brand-new row.
function openAddCollegeInfoModal() {
  document.getElementById('college-info-modal-title').textContent = 'Add College Info';
  document.getElementById('info-id').value = '';
  document.getElementById('info-topic').value = '';
  document.getElementById('info-details').value = '';

  const modalElement = document.getElementById('collegeInfoModal');
  const modalInstance = bootstrap.Modal.getOrCreateInstance(modalElement);
  modalInstance.show();
}

// Find the clicked row in collegeInfoRows and pre-fill the modal for editing.
function handleEditButtonClick(event) {
  const clickedId = Number(event.currentTarget.getAttribute('data-id'));
  let selectedItem = null;
  for (let i = 0; i < collegeInfoRows.length; i++) {
    if (collegeInfoRows[i].id === clickedId) {
      selectedItem = collegeInfoRows[i];
      break;
    }
  }
  if (!selectedItem) {
    return;
  }

  document.getElementById('college-info-modal-title').textContent = 'Edit College Info';
  document.getElementById('info-id').value = String(selectedItem.id);
  document.getElementById('info-topic').value = selectedItem.topic;
  document.getElementById('info-details').value = selectedItem.details;

  const modalElement = document.getElementById('collegeInfoModal');
  const modalInstance = bootstrap.Modal.getOrCreateInstance(modalElement);
  modalInstance.show();
}

// Submit the form: POST creates a new row, PATCH updates an existing row.
async function handleCollegeInfoSubmit(event) {
  // preventDefault() stops the browser from reloading the entire page on form submit.
  event.preventDefault();

  const existingId = document.getElementById('info-id').value.trim();
  const topic = document.getElementById('info-topic').value.trim();
  const details = document.getElementById('info-details').value.trim();
  const payload = { topic: topic, details: details };

  try {
    if (existingId) {
      await SC_API.patch('/college-info/' + existingId, payload);
      SC_COMMON.toast('College info updated.', 'success');
    } else {
      await SC_API.post('/college-info', payload);
      SC_COMMON.toast('College info added.', 'success');
    }

    const modalElement = document.getElementById('collegeInfoModal');
    const modalInstance = bootstrap.Modal.getInstance(modalElement);
    if (modalInstance) {
      modalInstance.hide();
    }
    await loadCollegeInfoRows();
  } catch (error) {
    SC_COMMON.showInlineAlert('college-info-alert', error.message, 'danger');
    SC_COMMON.toast(error.message, 'error');
  }
}

// Ask for confirmation and call DELETE /api/college-info/{id}.
async function handleDeleteButtonClick(event) {
  const targetId = event.currentTarget.getAttribute('data-id');
  const confirmed = await SC_MODAL.confirm({
    title: 'Delete College Info',
    message: 'Are you sure you want to permanently delete this verified fact?',
    confirmText: 'Delete'
  });
  if (!confirmed) {
    return;
  }

  try {
    await SC_API.delete('/college-info/' + targetId);
    SC_COMMON.toast('College info deleted.', 'success');
    await loadCollegeInfoRows();
  } catch (error) {
    SC_COMMON.toast(error.message, 'error');
  }
}

// Start the page controller when the script loads.
initCollegeInfoPage();
