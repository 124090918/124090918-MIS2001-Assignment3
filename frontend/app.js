/* TaskFlow frontend: talks to the Flask API through relative /api paths. */

const API = "/api";
const list = document.getElementById("task-list");
const countLabel = document.getElementById("task-count");
const toast = document.getElementById("toast");
const modal = document.getElementById("edit-modal");
let tasks = [];
let activeFilter = "all";
let toastTimer;

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[ch]));
}

function showToast(message, isError = false) {
  toast.textContent = message;
  toast.style.background = isError ? "#b91c1c" : "#172033";
  toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.hidden = true; }, 2600);
}

async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try { message = (await response.json()).error || message; } catch (_) { /* keep default */ }
    throw new Error(message);
  }
  return response.status === 204 ? null : response.json();
}

function formatDate(value) {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleString();
}

function renderStats() {
  document.getElementById("stat-total").textContent = stats.total;
  document.getElementById("stat-todo").textContent = stats.todo;
  document.getElementById("stat-progress").textContent = stats.in_progress;
  document.getElementById("stat-done").textContent = stats.done;
}
let stats = { total: 0, todo: 0, in_progress: 0, done: 0 };

function renderTasks() {
  const visible = activeFilter === "all" ? tasks : tasks.filter((task) => task.status === activeFilter);
  countLabel.textContent = `${visible.length} of ${tasks.length} task${tasks.length === 1 ? "" : "s"}`;

  if (visible.length === 0) {
    list.innerHTML = '<p class="empty">No tasks here yet. Add one to get started.</p>';
    return;
  }

  list.innerHTML = visible.map((task) => `
    <article class="task-card ${escapeHtml(task.status)}" data-id="${task.id}">
      <div class="task-main">
        <div class="task-title">${escapeHtml(task.title)}</div>
        <p class="task-desc">${escapeHtml(task.description) || "No description provided."}</p>
        <div class="task-meta">
          <span class="badge status ${escapeHtml(task.status)}">${escapeHtml(task.status.replace("_", " "))}</span>
          <span class="badge priority ${escapeHtml(task.priority)}">${escapeHtml(task.priority)} priority</span>
          <time>${escapeHtml(formatDate(task.created_at))}</time>
        </div>
      </div>
      <div class="task-actions">
        <button data-action="advance" title="Move to the next status">Advance</button>
        <button data-action="edit">Edit</button>
        <button data-action="delete" class="delete">Delete</button>
      </div>
    </article>
  `).join("");
}

async function refresh() {
  try {
    [tasks, stats] = await Promise.all([api("/tasks"), api("/stats")]);
    renderStats();
    renderTasks();
    document.getElementById("sync-indicator").textContent = "● Live";
    document.getElementById("sync-indicator").classList.remove("offline");
  } catch (error) {
    list.innerHTML = `<p class="empty">Cannot reach the API: ${escapeHtml(error.message)}</p>`;
    document.getElementById("sync-indicator").textContent = "● Offline";
    document.getElementById("sync-indicator").classList.add("offline");
  }
}

document.getElementById("task-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = {
    title: form.title.value,
    description: form.description.value,
    status: form.status.value,
    priority: form.priority.value,
  };
  try {
    await api("/tasks", { method: "POST", body: JSON.stringify(payload) });
    form.reset();
    form.priority.value = "medium";
    showToast("Task added");
    await refresh();
  } catch (error) {
    showToast(error.message, true);
  }
});

document.getElementById("filters").addEventListener("click", (event) => {
  const chip = event.target.closest("button[data-filter]");
  if (!chip) return;
  activeFilter = chip.dataset.filter;
  document.querySelectorAll("#filters .chip").forEach((el) => el.classList.toggle("active", el === chip));
  renderTasks();
});

list.addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;
  const id = Number(button.closest(".task-card").dataset.id);
  const task = tasks.find((item) => item.id === id);
  if (!task) return;

  if (button.dataset.action === "edit") {
    document.getElementById("edit-id").value = id;
    document.getElementById("edit-name").value = task.title;
    document.getElementById("edit-description").value = task.description;
    document.getElementById("edit-status").value = task.status;
    document.getElementById("edit-priority").value = task.priority;
    modal.hidden = false;
    return;
  }

  if (button.dataset.action === "advance") {
    const order = ["todo", "in_progress", "done"];
    const next = order[(order.indexOf(task.status) + 1) % order.length];
    try {
      await api(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify({ status: next }) });
      showToast(`Moved to ${next.replace("_", " ")}`);
      await refresh();
    } catch (error) {
      showToast(error.message, true);
    }
    return;
  }

  if (button.dataset.action === "delete") {
    if (!window.confirm(`Delete "${task.title}"?`)) return;
    try {
      await api(`/tasks/${id}`, { method: "DELETE" });
      showToast("Task deleted");
      await refresh();
    } catch (error) {
      showToast(error.message, true);
    }
  }
});

document.getElementById("cancel-edit").addEventListener("click", () => { modal.hidden = true; });
modal.addEventListener("click", (event) => { if (event.target === modal) modal.hidden = true; });

document.getElementById("edit-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const id = document.getElementById("edit-id").value;
  const payload = {
    title: document.getElementById("edit-name").value,
    description: document.getElementById("edit-description").value,
    status: document.getElementById("edit-status").value,
    priority: document.getElementById("edit-priority").value,
  };
  try {
    await api(`/tasks/${id}`, { method: "PUT", body: JSON.stringify(payload) });
    modal.hidden = true;
    showToast("Changes saved");
    await refresh();
  } catch (error) {
    showToast(error.message, true);
  }
});

refresh();
