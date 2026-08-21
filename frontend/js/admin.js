"use strict";

/**
 * Admin dashboard behavior.
 *
 * SECURITY NOTES:
 * - The session lives in an HttpOnly cookie the browser sends automatically
 *   with `credentials: "include"`. JavaScript never reads or stores it.
 * - The CSRF token is NOT a browser-readable cookie (a separate cookie set
 *   by the backend would not be visible to this page's JS when the
 *   frontend and backend are on different domains, e.g. Netlify + Render).
 *   Instead the backend hands it to us once, embedded in the JSON body of
 *   the login/`/me` responses. We keep it only in this in-memory variable
 *   (never localStorage) and echo it back in the X-CSRF-Token header on
 *   every mutating request. It's lost on a page reload, which is why
 *   checkSession() re-fetches it from `/me` on every load.
 * - The server independently verifies both the session cookie and this
 *   header on every mutating endpoint - hiding/showing buttons here is a
 *   UX nicety only, never the actual access control.
 * - All project data rendered from the API uses textContent, never
 *   innerHTML, so admin-entered content can't execute as markup either.
 */

const API_BASE_URL = window.APP_CONFIG.API_BASE_URL;

/* ---------- In-memory CSRF token (never persisted) ---------- */
let csrfToken = null;

function csrfHeaders() {
  return csrfToken ? { "X-CSRF-Token": csrfToken } : {};
}

async function apiFetch(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...csrfHeaders(),
      ...(options.headers || {}),
    },
    ...options,
  });
  return response;
}

/* ---------- View switching ---------- */
const loginView = document.getElementById("loginView");
const dashboardView = document.getElementById("dashboardView");

function showLogin() {
  csrfToken = null;
  loginView.classList.remove("hidden");
  dashboardView.classList.add("hidden");
}
function showDashboard() {
  loginView.classList.add("hidden");
  dashboardView.classList.remove("hidden");
}

/* ---------- Session check on load ---------- */
async function checkSession() {
  try {
    const response = await apiFetch("/api/auth/me", { method: "GET" });
    if (response.ok) {
      const admin = await response.json();
      csrfToken = admin.csrf_token;
      document.getElementById("adminIdentity").textContent = `Signed in as ${admin.username}`;
      showDashboard();
      loadProjects();
      return;
    }
  } catch (_) {
    /* fall through to login */
  }
  showLogin();
}

/* ---------- Login ---------- */
const loginForm = document.getElementById("loginForm");
const loginError = document.getElementById("loginError");
const loginSubmit = document.getElementById("loginSubmit");

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  loginError.textContent = "";
  loginSubmit.disabled = true;

  const username = document.getElementById("username").value.trim();
  const password = document.getElementById("password").value;

  try {
    const response = await apiFetch("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });

    if (response.status === 429) {
      loginError.textContent = "Too many attempts. Please wait a few minutes and try again.";
      return;
    }
    if (!response.ok) {
      loginError.textContent = "Invalid username or password.";
      return;
    }

    document.getElementById("password").value = "";
    await checkSession();
  } catch (error) {
    loginError.textContent = "Unable to reach the server. Please try again.";
  } finally {
    loginSubmit.disabled = false;
  }
});

/* ---------- Logout ---------- */
document.getElementById("logoutBtn").addEventListener("click", async () => {
  try {
    await apiFetch("/api/auth/logout", { method: "POST" });
  } finally {
    showLogin();
  }
});

/* ---------- Dashboard: load + render projects ---------- */
const dashboardStatus = document.getElementById("dashboardStatus");
const dashboardError = document.getElementById("dashboardError");
const adminProjectsList = document.getElementById("adminProjectsList");

let currentProjects = [];

function renderAdminProjects() {
  adminProjectsList.innerHTML = "";
  if (currentProjects.length === 0) {
    dashboardStatus.textContent = "No projects yet. Click \u201c+ Add Project\u201d to create one.";
    dashboardStatus.classList.remove("hidden");
    return;
  }
  dashboardStatus.classList.add("hidden");

  const fragment = document.createDocumentFragment();
  currentProjects.forEach((project) => {
    const card = document.createElement("div");
    card.className = "admin-project-card";

    const title = document.createElement("h3");
    title.textContent = project.title;

    const meta = document.createElement("p");
    meta.className = "admin-project-meta";
    meta.textContent = `Updated ${new Date(project.updated_at).toLocaleString()}`;

    card.append(title, meta);

    if (project.featured) {
      const badge = document.createElement("span");
      badge.className = "admin-project-badge";
      badge.textContent = "Featured";
      card.appendChild(badge);
    }

    const actions = document.createElement("div");
    actions.className = "admin-project-actions";

    const editBtn = document.createElement("button");
    editBtn.className = "btn btn-outline btn-small";
    editBtn.textContent = "Edit";
    editBtn.addEventListener("click", () => openProjectModal(project));

    const deleteBtn = document.createElement("button");
    deleteBtn.className = "btn btn-danger btn-small";
    deleteBtn.textContent = "Delete";
    deleteBtn.addEventListener("click", () => openDeleteModal(project));

    actions.append(editBtn, deleteBtn);
    card.appendChild(actions);

    fragment.appendChild(card);
  });
  adminProjectsList.appendChild(fragment);
}

async function loadProjects() {
  dashboardError.textContent = "";
  dashboardStatus.textContent = "Loading projects...";
  dashboardStatus.classList.remove("hidden");

  const response = await apiFetch("/api/projects", { method: "GET" });

  if (response.status === 401) {
    showLogin();
    return;
  }
  if (!response.ok) {
    dashboardStatus.classList.add("hidden");
    dashboardError.textContent = "Projects are temporarily unavailable.";
    return;
  }

  currentProjects = await response.json();
  renderAdminProjects();
}

/* ---------- Project modal (add/edit) ---------- */
const projectModal = document.getElementById("projectModal");
const projectForm = document.getElementById("projectForm");
const modalTitle = document.getElementById("modalTitle");
const formError = document.getElementById("formError");

function openProjectModal(project = null) {
  formError.textContent = "";
  projectForm.reset();
  document.getElementById("projectId").value = "";

  if (project) {
    modalTitle.textContent = "Edit Project";
    document.getElementById("projectId").value = project.id;
    document.getElementById("title").value = project.title;
    document.getElementById("description").value = project.description;
    document.getElementById("technologies").value = (project.technologies || []).join(", ");
    document.getElementById("image_url").value = project.image_url || "";
    document.getElementById("github_url").value = project.github_url || "";
    document.getElementById("live_demo_url").value = project.live_demo_url || "";
    document.getElementById("featured").checked = !!project.featured;
  } else {
    modalTitle.textContent = "Add Project";
  }

  projectModal.classList.remove("hidden");
}

function closeProjectModal() {
  projectModal.classList.add("hidden");
}

document.getElementById("addProjectBtn").addEventListener("click", () => openProjectModal());
document.getElementById("closeModalBtn").addEventListener("click", closeProjectModal);
document.getElementById("cancelModalBtn").addEventListener("click", closeProjectModal);

// Close only on a genuine click on the backdrop itself - not when the
// user starts a text selection inside the modal and the mouse drifts
// outside the modal box before releasing (that used to look like a
// "click" on the overlay and closed the modal mid-selection).
let projectModalMouseDownOnOverlay = false;
projectModal.addEventListener("mousedown", (event) => {
  projectModalMouseDownOnOverlay = event.target === projectModal;
});
projectModal.addEventListener("click", (event) => {
  if (event.target === projectModal && projectModalMouseDownOnOverlay) {
    closeProjectModal();
  }
  projectModalMouseDownOnOverlay = false;
});

projectForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  formError.textContent = "";

  const id = document.getElementById("projectId").value;
  const payload = {
    title: document.getElementById("title").value.trim(),
    description: document.getElementById("description").value.trim(),
    technologies: document
      .getElementById("technologies")
      .value.split(",")
      .map((t) => t.trim())
      .filter(Boolean),
    image_url: document.getElementById("image_url").value.trim() || null,
    github_url: document.getElementById("github_url").value.trim() || null,
    live_demo_url: document.getElementById("live_demo_url").value.trim() || null,
    featured: document.getElementById("featured").checked,
  };

  const saveBtn = document.getElementById("saveProjectBtn");
  saveBtn.disabled = true;

  try {
    const response = await apiFetch(id ? `/api/projects/${id}` : "/api/projects", {
      method: id ? "PUT" : "POST",
      body: JSON.stringify(payload),
    });

    if (response.status === 401) {
      showLogin();
      return;
    }
    if (response.status === 403) {
      formError.textContent = "Session could not be verified. Please log in again.";
      return;
    }
    if (response.status === 422) {
      const data = await response.json();
      formError.textContent = data.detail === "Invalid request data." ? "Please check the URLs and fields you entered." : "Please check your input.";
      return;
    }
    if (!response.ok) {
      formError.textContent = "Something went wrong. Please try again.";
      return;
    }

    closeProjectModal();
    await loadProjects();
  } catch (error) {
    formError.textContent = "Unable to reach the server. Please try again.";
  } finally {
    saveBtn.disabled = false;
  }
});

/* ---------- Delete confirmation modal ---------- */
const deleteModal = document.getElementById("deleteModal");
const deleteError = document.getElementById("deleteError");
let projectPendingDelete = null;

function openDeleteModal(project) {
  deleteError.textContent = "";
  projectPendingDelete = project;
  document.getElementById("deleteProjectName").textContent = project.title;
  deleteModal.classList.remove("hidden");
}
function closeDeleteModal() {
  deleteModal.classList.add("hidden");
  projectPendingDelete = null;
}

document.getElementById("closeDeleteModalBtn").addEventListener("click", closeDeleteModal);
document.getElementById("cancelDeleteBtn").addEventListener("click", closeDeleteModal);

let deleteModalMouseDownOnOverlay = false;
deleteModal.addEventListener("mousedown", (event) => {
  deleteModalMouseDownOnOverlay = event.target === deleteModal;
});
deleteModal.addEventListener("click", (event) => {
  if (event.target === deleteModal && deleteModalMouseDownOnOverlay) {
    closeDeleteModal();
  }
  deleteModalMouseDownOnOverlay = false;
});

document.getElementById("confirmDeleteBtn").addEventListener("click", async () => {
  if (!projectPendingDelete) return;
  deleteError.textContent = "";
  const confirmBtn = document.getElementById("confirmDeleteBtn");
  confirmBtn.disabled = true;

  try {
    const response = await apiFetch(`/api/projects/${projectPendingDelete.id}`, {
      method: "DELETE",
    });

    if (response.status === 401) {
      showLogin();
      return;
    }
    if (!response.ok && response.status !== 204) {
      deleteError.textContent = "Could not delete this project. Please try again.";
      return;
    }

    closeDeleteModal();
    await loadProjects();
  } catch (error) {
    deleteError.textContent = "Unable to reach the server. Please try again.";
  } finally {
    confirmBtn.disabled = false;
  }
});

/* ---------- Init ---------- */
checkSession();