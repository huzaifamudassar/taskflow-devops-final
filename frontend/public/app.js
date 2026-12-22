// TaskFlow frontend (tier 1). Every call goes to /api/... on the SAME origin;
// Nginx forwards it to the backend service, so the browser never needs the backend address.
const API_BASE = '/api';

const taskList = document.getElementById('task-list');
const taskForm = document.getElementById('task-form');
const titleInput = document.getElementById('task-title');
const message = document.getElementById('message');

function showMessage(text, ok) {
  message.textContent = text;
  message.className = ok ? 'ok' : 'error';
}

async function checkHealth() {
  const pill = document.getElementById('system-status');
  const label = document.getElementById('system-status-text');
  try {
    const response = await fetch(`${API_BASE}/health`);
    const health = await response.json();
    const ok = response.ok && health.database === 'connected';
    pill.className = `status-pill ${ok ? 'status-ok' : 'status-error'}`;
    label.textContent = ok ? 'Backend + database connected' : 'Database unreachable';
    document.getElementById('info-backend').textContent = health.status;
    document.getElementById('info-database').textContent = health.database;
    document.getElementById('info-engine').textContent = health.database_engine || '–';
    document.getElementById('info-host').textContent = health.hostname || '–';
  } catch (error) {
    pill.className = 'status-pill status-error';
    label.textContent = 'Backend unreachable';
    document.getElementById('info-backend').textContent = 'unreachable';
  }
}

function renderTask(task) {
  const row = document.createElement('article');
  row.className = 'task';
  row.dataset.id = task.id;

  const title = document.createElement('span');
  title.className = 'task-title';
  title.textContent = task.title;

  const actions = document.createElement('div');
  actions.className = 'task-actions';

  const select = document.createElement('select');
  select.className = 'status-select';
  select.setAttribute('aria-label', `Status for ${task.title}`);
  ['Pending', 'In Progress', 'Completed'].forEach(status => {
    const option = document.createElement('option');
    option.value = status;
    option.textContent = status;
    option.selected = task.status === status;
    select.appendChild(option);
  });
  select.addEventListener('change', async () => {
    const response = await fetch(`${API_BASE}/tasks/${task.id}`, {
      method: 'PATCH', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: select.value })
    });
    if (response.ok) loadTasks(); else showMessage('Could not update task status.', false);
  });

  const remove = document.createElement('button');
  remove.className = 'delete';
  remove.type = 'button';
  remove.textContent = 'Delete';
  remove.addEventListener('click', async () => {
    const response = await fetch(`${API_BASE}/tasks/${task.id}`, { method: 'DELETE' });
    if (response.ok) { showMessage('Task deleted.', true); loadTasks(); }
    else showMessage('Could not delete task.', false);
  });

  actions.append(select, remove);
  row.append(title, actions);
  return row;
}

async function loadTasks() {
  try {
    const response = await fetch(`${API_BASE}/tasks`);
    if (!response.ok) throw new Error('Could not load tasks.');
    const tasks = await response.json();
    document.getElementById('total-count').textContent = tasks.length;
    document.getElementById('progress-count').textContent = tasks.filter(t => t.status === 'In Progress').length;
    document.getElementById('completed-count').textContent = tasks.filter(t => t.status === 'Completed').length;
    taskList.innerHTML = '';
    if (tasks.length === 0) {
      taskList.innerHTML = '<p class="empty">No tasks yet. Create your first task above.</p>';
      return;
    }
    tasks.forEach(task => taskList.appendChild(renderTask(task)));
  } catch (error) {
    taskList.innerHTML = '<p class="empty">Could not connect to the backend API. Check the backend container/pod logs.</p>';
  }
}

taskForm.addEventListener('submit', async event => {
  event.preventDefault();
  const title = titleInput.value.trim();
  if (!title) { showMessage('Please enter a task title.', false); return; }
  try {
    const response = await fetch(`${API_BASE}/tasks`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title })
    });
    const result = await response.json();
    if (!response.ok) { showMessage(result.error || 'Could not add task.', false); return; }
    titleInput.value = '';
    showMessage('Task added successfully.', true);
    loadTasks();
  } catch (error) {
    showMessage('Could not connect to the server.', false);
  }
});

// Simple hash-based navigation between the two views
function showView() {
  const about = location.hash === '#about';
  document.getElementById('tasks-view').hidden = about;
  document.getElementById('about-view').hidden = !about;
  document.getElementById('nav-tasks').classList.toggle('active', !about);
  document.getElementById('nav-about').classList.toggle('active', about);
  if (about) checkHealth();
}
window.addEventListener('hashchange', showView);

document.getElementById('refresh-button').addEventListener('click', () => { loadTasks(); checkHealth(); });
showView();
checkHealth();
loadTasks();
