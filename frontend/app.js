"use strict";

const state = {
  services: [],
  selectedId: null,
  selectedService: null,
  editingId: null,
  searchQuery: "",
  lastFailedAction: null,
};

const els = {
  apiStatus: document.getElementById("api-status"),
  banner: document.getElementById("feedback-banner"),
  bannerMessage: document.getElementById("feedback-message"),
  btnRetry: document.getElementById("btn-retry"),
  btnDismissBanner: document.getElementById("btn-dismiss-banner"),
  btnNewService: document.getElementById("btn-new-service"),
  btnRefresh: document.getElementById("btn-refresh"),
  btnEmptyCreate: document.getElementById("btn-empty-create"),
  btnClearSearch: document.getElementById("btn-clear-search"),
  btnListRetry: document.getElementById("btn-list-retry"),
  btnDetailRetry: document.getElementById("btn-detail-retry"),
  btnEditService: document.getElementById("btn-edit-service"),
  searchInput: document.getElementById("search-input"),
  serviceCount: document.getElementById("service-count"),
  serviceList: document.getElementById("service-list"),
  listLoading: document.getElementById("list-loading"),
  listError: document.getElementById("list-error"),
  listErrorText: document.getElementById("list-error-text"),
  listEmpty: document.getElementById("list-empty"),
  listNoMatch: document.getElementById("list-no-match"),
  detailPlaceholder: document.getElementById("detail-placeholder"),
  detailLoading: document.getElementById("detail-loading"),
  detailError: document.getElementById("detail-error"),
  detailErrorText: document.getElementById("detail-error-text"),
  detailContent: document.getElementById("detail-content"),
  detailId: document.getElementById("detail-id"),
  detailName: document.getElementById("detail-name"),
  detailStatus: document.getElementById("detail-status"),
  detailOwner: document.getElementById("detail-owner"),
  detailStack: document.getElementById("detail-stack"),
  detailRepo: document.getElementById("detail-repo"),
  detailDocs: document.getElementById("detail-docs"),
  detailCreated: document.getElementById("detail-created"),
  modalBackdrop: document.getElementById("modal-backdrop"),
  modalTitle: document.getElementById("modal-title"),
  btnCloseModal: document.getElementById("btn-close-modal"),
  btnCancelModal: document.getElementById("btn-cancel-modal"),
  btnSubmitForm: document.getElementById("btn-submit-form"),
  serviceForm: document.getElementById("service-form"),
  formError: document.getElementById("form-error"),
  fields: {
    name: document.getElementById("field-name"),
    owner: document.getElementById("field-owner"),
    status: document.getElementById("field-status"),
    technology_stack: document.getElementById("field-stack"),
    repository_url: document.getElementById("field-repo"),
    documentation_url: document.getElementById("field-docs"),
  },
  fieldErrors: {
    name: document.getElementById("error-name"),
    owner: document.getElementById("error-owner"),
    status: document.getElementById("error-status"),
    technology_stack: document.getElementById("error-technology_stack"),
    repository_url: document.getElementById("error-repository_url"),
    documentation_url: document.getElementById("error-documentation_url"),
  },
};

class ApiError extends Error {
  constructor(status, message, fieldErrors = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

function setVisible(element, visible) {
  element.classList.toggle("hidden", !visible);
}

function setApiStatus(statusText, modifier) {
  els.apiStatus.textContent = statusText;
  els.apiStatus.className = `status-pill ${modifier}`;
}

function showBanner(message, type = "success", retryFn = null) {
  els.bannerMessage.textContent = message;
  els.banner.className = `banner banner--${type}`;
  state.lastFailedAction = retryFn;
  setVisible(els.btnRetry, typeof retryFn === "function");
  setVisible(els.banner, true);
}

function hideBanner() {
  setVisible(els.banner, false);
  state.lastFailedAction = null;
}

function parseErrorPayload(status, payload) {
  const fieldErrors = {};
  let message = `Request failed (HTTP ${status}).`;

  if (payload && typeof payload === "object") {
    if (typeof payload.detail === "string") {
      message = payload.detail;
    } else if (Array.isArray(payload.detail)) {
      const messages = [];
      for (const item of payload.detail) {
        const msg = typeof item.msg === "string" ? item.msg : "Invalid value.";
        const loc = Array.isArray(item.loc) ? item.loc : [];
        const fieldName = loc[loc.length - 1];
        if (typeof fieldName === "string" && fieldName in els.fieldErrors) {
          fieldErrors[fieldName] = msg;
        }
        messages.push(
          typeof fieldName === "string" ? `${fieldName}: ${msg}` : msg
        );
      }
      if (messages.length > 0) {
        message = messages.join(" ");
      }
    }
  }

  if (status === 404 && !payload?.detail) {
    message = "The requested service was not found.";
  } else if (status === 409 && !payload?.detail) {
    message = "A service with this name already exists.";
  } else if (status === 422 && message === `Request failed (HTTP ${status}).`) {
    message = "Please review the highlighted fields and try again.";
  }

  return new ApiError(status, message, fieldErrors);
}

async function apiRequest(url, options = {}) {
  let response;
  try {
    response = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    });
  } catch (_networkError) {
    throw new ApiError(
      0,
      "Unable to reach the DevPortal AI API. Check that the server is running and try again."
    );
  }

  let payload = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      payload = await response.json();
    } catch (_parseError) {
      payload = null;
    }
  }

  if (!response.ok) {
    throw parseErrorPayload(response.status, payload);
  }

  return payload;
}

function getStatusBadgeClass(statusValue) {
  const normalized = String(statusValue || "").trim().toLowerCase();
  if (normalized === "active") return "badge badge--active";
  if (normalized === "maintenance") return "badge badge--maintenance";
  if (normalized === "deprecated" || normalized === "inactive") {
    return "badge badge--deprecated";
  }
  return "badge";
}

function isSafeHttpUrl(rawValue) {
  if (!rawValue || typeof rawValue !== "string") return false;
  try {
    const parsed = new URL(rawValue);
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch (_err) {
    return false;
  }
}

function renderUrlField(container, rawValue) {
  container.replaceChildren();
  const trimmed = typeof rawValue === "string" ? rawValue.trim() : "";

  if (!trimmed) {
    const span = document.createElement("span");
    span.className = "detail-none";
    span.textContent = "Not provided";
    container.appendChild(span);
    return;
  }

  if (isSafeHttpUrl(trimmed)) {
    const link = document.createElement("a");
    link.href = trimmed;
    link.textContent = trimmed;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.className = "detail-link";
    container.appendChild(link);
    return;
  }

  const text = document.createElement("span");
  text.className = "detail-placeholder-text";
  text.textContent = trimmed;
  container.appendChild(text);
}

function formatDate(isoValue) {
  if (!isoValue) return "—";
  const parsed = new Date(isoValue);
  if (Number.isNaN(parsed.getTime())) return String(isoValue);
  return parsed.toLocaleString();
}

function getFilteredServices() {
  const query = state.searchQuery.trim().toLowerCase();
  if (!query) return state.services;
  return state.services.filter((service) => {
    const haystack = [
      service.name,
      service.owner,
      service.technology_stack,
      service.status,
      service.repository_url || "",
      service.documentation_url || "",
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(query);
  });
}

function setListView(mode, errorMessage = "") {
  setVisible(els.listLoading, mode === "loading");
  setVisible(els.listError, mode === "error");
  setVisible(els.listEmpty, mode === "empty");
  setVisible(els.listNoMatch, mode === "nomatch");
  setVisible(els.serviceList, mode === "list");
  if (mode === "error") {
    els.listErrorText.textContent = errorMessage;
  }
}

function setDetailView(mode, errorMessage = "") {
  setVisible(els.detailPlaceholder, mode === "placeholder");
  setVisible(els.detailLoading, mode === "loading");
  setVisible(els.detailError, mode === "error");
  setVisible(els.detailContent, mode === "content");
  if (mode === "error") {
    els.detailErrorText.textContent = errorMessage;
  }
}

function renderServiceList() {
  const total = state.services.length;
  const filtered = getFilteredServices();
  const suffix = total === 1 ? "service" : "services";
  if (state.searchQuery.trim()) {
    els.serviceCount.textContent = `${filtered.length} of ${total} ${suffix}`;
  } else {
    els.serviceCount.textContent = `${total} ${suffix}`;
  }

  els.serviceList.replaceChildren();

  if (total === 0) {
    setListView("empty");
    return;
  }

  if (filtered.length === 0) {
    setListView("nomatch");
    return;
  }

  for (const service of filtered) {
    const li = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "service-item";
    if (service.id === state.selectedId) {
      button.classList.add("service-item--selected");
    }
    button.setAttribute("aria-pressed", String(service.id === state.selectedId));
    button.addEventListener("click", () => {
      loadServiceDetail(service.id);
    });

    const topRow = document.createElement("div");
    topRow.className = "service-item-top";

    const nameEl = document.createElement("span");
    nameEl.className = "service-item-name";
    nameEl.textContent = service.name;

    const badgeEl = document.createElement("span");
    badgeEl.className = getStatusBadgeClass(service.status);
    badgeEl.textContent = service.status;

    topRow.appendChild(nameEl);
    topRow.appendChild(badgeEl);

    const metaEl = document.createElement("p");
    metaEl.className = "service-item-meta";
    metaEl.textContent = `${service.owner} · ${service.technology_stack}`;

    button.appendChild(topRow);
    button.appendChild(metaEl);
    li.appendChild(button);
    els.serviceList.appendChild(li);
  }

  setListView("list");
}

function renderServiceDetail(service) {
  state.selectedService = service;
  els.detailId.textContent = String(service.id);
  els.detailName.textContent = service.name;
  els.detailStatus.textContent = service.status;
  els.detailStatus.className = getStatusBadgeClass(service.status);
  els.detailOwner.textContent = service.owner;
  els.detailStack.textContent = service.technology_stack;
  renderUrlField(els.detailRepo, service.repository_url);
  renderUrlField(els.detailDocs, service.documentation_url);
  els.detailCreated.textContent = formatDate(service.created_at);
  setDetailView("content");
}

async function checkApiHealth() {
  try {
    const data = await apiRequest("/health");
    if (data && data.status === "ok") {
      setApiStatus("API online", "status-pill--ok");
    } else {
      setApiStatus("API degraded", "status-pill--error");
    }
  } catch (_error) {
    setApiStatus("API offline", "status-pill--error");
  }
}

async function loadServices({ keepSelection = true } = {}) {
  setListView("loading");
  try {
    const data = await apiRequest("/services");
    state.services = Array.isArray(data) ? data : [];
    setApiStatus("API online", "status-pill--ok");

    if (!keepSelection) {
      state.selectedId = null;
      state.selectedService = null;
      setDetailView("placeholder");
    }

    renderServiceList();
  } catch (error) {
    setApiStatus("API offline", "status-pill--error");
    setListView("error", error.message);
    showBanner(error.message, "error", () => loadServices({ keepSelection }));
  }
}

async function loadServiceDetail(serviceId) {
  state.selectedId = serviceId;
  renderServiceList();
  setDetailView("loading");

  try {
    const service = await apiRequest(`/services/${encodeURIComponent(serviceId)}`);
    renderServiceDetail(service);
  } catch (error) {
    state.selectedService = null;
    if (error.status === 404) {
      setDetailView("error", error.message || "Service not found.");
      showBanner("Service not found. The catalog list may be out of date.", "error", () =>
        loadServices({ keepSelection: false })
      );
    } else {
      setDetailView("error", error.message);
      showBanner(error.message, "error", () => loadServiceDetail(serviceId));
    }
  }
}

function clearFormErrors() {
  setVisible(els.formError, false);
  els.formError.textContent = "";
  for (const fieldName of Object.keys(els.fields)) {
    els.fields[fieldName].classList.remove("input-invalid");
    els.fieldErrors[fieldName].textContent = "";
    setVisible(els.fieldErrors[fieldName], false);
  }
}

function showFormErrors(message, fieldErrors = {}) {
  if (message) {
    els.formError.textContent = message;
    setVisible(els.formError, true);
  }
  for (const [fieldName, msg] of Object.entries(fieldErrors)) {
    if (fieldName in els.fields && msg) {
      els.fields[fieldName].classList.add("input-invalid");
      els.fieldErrors[fieldName].textContent = msg;
      setVisible(els.fieldErrors[fieldName], true);
    }
  }
}

function openCreateModal() {
  state.editingId = null;
  clearFormErrors();
  els.modalTitle.textContent = "Register Service";
  els.btnSubmitForm.textContent = "Register Service";
  els.serviceForm.reset();
  els.fields.status.value = "active";
  setVisible(els.modalBackdrop, true);
  els.fields.name.focus();
}

function openEditModal(service) {
  state.editingId = service.id;
  clearFormErrors();
  els.modalTitle.textContent = `Edit Service #${service.id}`;
  els.btnSubmitForm.textContent = "Save Changes";
  els.fields.name.value = service.name || "";
  els.fields.owner.value = service.owner || "";
  els.fields.status.value = service.status || "active";
  els.fields.technology_stack.value = service.technology_stack || "";
  els.fields.repository_url.value = service.repository_url || "";
  els.fields.documentation_url.value = service.documentation_url || "";
  setVisible(els.modalBackdrop, true);
  els.fields.name.focus();
}

function closeModal() {
  setVisible(els.modalBackdrop, false);
  state.editingId = null;
  clearFormErrors();
}

function buildPayloadFromForm() {
  const repoRaw = els.fields.repository_url.value.trim();
  const docsRaw = els.fields.documentation_url.value.trim();
  return {
    name: els.fields.name.value.trim(),
    owner: els.fields.owner.value.trim(),
    status: els.fields.status.value.trim(),
    technology_stack: els.fields.technology_stack.value.trim(),
    repository_url: repoRaw ? repoRaw : null,
    documentation_url: docsRaw ? docsRaw : null,
  };
}

function validatePayloadClientSide(payload) {
  const errors = {};
  if (!payload.name) errors.name = "Service name is required.";
  if (!payload.owner) errors.owner = "Owner is required.";
  if (!payload.status) errors.status = "Status is required.";
  if (!payload.technology_stack) {
    errors.technology_stack = "Technology stack is required.";
  }
  return errors;
}

async function handleFormSubmit(event) {
  event.preventDefault();
  clearFormErrors();

  const payload = buildPayloadFromForm();
  const clientErrors = validatePayloadClientSide(payload);
  if (Object.keys(clientErrors).length > 0) {
    showFormErrors("Please complete all required fields.", clientErrors);
    return;
  }

  const isEdit = state.editingId !== null;
  const targetUrl = isEdit
    ? `/services/${encodeURIComponent(state.editingId)}`
    : "/services";
  const method = isEdit ? "PUT" : "POST";

  els.btnSubmitForm.disabled = true;
  els.btnSubmitForm.textContent = isEdit ? "Saving…" : "Registering…";

  try {
    const saved = await apiRequest(targetUrl, {
      method,
      body: JSON.stringify(payload),
    });

    closeModal();
    state.selectedId = saved.id;
    await loadServices({ keepSelection: true });
    renderServiceDetail(saved);
    showBanner(
      isEdit
        ? `Updated "${saved.name}".`
        : `Registered "${saved.name}".`,
      "success"
    );
  } catch (error) {
    if (error.status === 409) {
      showFormErrors(error.message, { name: error.message });
    } else if (error.status === 422) {
      showFormErrors(error.message, error.fieldErrors);
    } else {
      showFormErrors(error.message);
    }
  } finally {
    els.btnSubmitForm.disabled = false;
    els.btnSubmitForm.textContent = isEdit ? "Save Changes" : "Register Service";
  }
}

function bindEvents() {
  els.btnNewService.addEventListener("click", openCreateModal);
  els.btnEmptyCreate.addEventListener("click", openCreateModal);
  els.btnRefresh.addEventListener("click", () => {
    hideBanner();
    loadServices({ keepSelection: true });
  });
  els.btnListRetry.addEventListener("click", () => {
    hideBanner();
    loadServices({ keepSelection: true });
  });
  els.btnDetailRetry.addEventListener("click", () => {
    if (state.selectedId !== null) {
      hideBanner();
      loadServiceDetail(state.selectedId);
    }
  });
  els.btnRetry.addEventListener("click", () => {
    const action = state.lastFailedAction;
    hideBanner();
    if (typeof action === "function") {
      action();
    }
  });
  els.btnDismissBanner.addEventListener("click", hideBanner);
  els.btnEditService.addEventListener("click", () => {
    if (state.selectedService) {
      openEditModal(state.selectedService);
    }
  });
  els.searchInput.addEventListener("input", (event) => {
    state.searchQuery = event.target.value;
    renderServiceList();
  });
  els.btnClearSearch.addEventListener("click", () => {
    state.searchQuery = "";
    els.searchInput.value = "";
    renderServiceList();
  });
  els.btnCloseModal.addEventListener("click", closeModal);
  els.btnCancelModal.addEventListener("click", closeModal);
  els.modalBackdrop.addEventListener("click", (event) => {
    if (event.target === els.modalBackdrop) {
      closeModal();
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !els.modalBackdrop.classList.contains("hidden")) {
      closeModal();
    }
  });
  els.serviceForm.addEventListener("submit", handleFormSubmit);
}

bindEvents();
checkApiHealth();
loadServices();
