import {
  ApiError,
  createDataset,
  createPolicy,
  createUser,
  createWorkflow,
  disablePlugin,
  disablePolicy,
  enablePlugin,
  getMe,
  getModelProvenance,
  getReadiness,
  getRecommendedPolicy,
  getReviewDecisionProvenance,
  getReviewTaskDetail,
  getWorkflow,
  getWorkflowJob,
  getWorkflowProvenance,
  getWorkflowStage,
  inspectPlugin,
  listAuditEvents,
  listAvailablePlugins,
  listDatasets,
  listDatasetVersions,
  listPlugins,
  listPolicies,
  listReviewTasks,
  listUsers,
  listWorkflows,
  login,
  logout,
  registerPlugin,
  runWorkflowAsync,
  setUnauthorizedHandler,
  submitReviewDecision,
  updateUser,
  uploadDatasetZip,
} from "/api.js";

const THEME_STORAGE_KEY = "ailf_theme";

const OPERATOR_TO_SYMBOL = {
  GREATER_THAN_OR_EQUAL: ">=",
  GREATER_THAN: ">",
  LESS_THAN_OR_EQUAL: "<=",
  LESS_THAN: "<",
  EQUAL: "==",
};

function formatOperator(op) {
  return OPERATOR_TO_SYMBOL[op] || op;
}

const WORKFLOW_STAGES = [
  "PRE_EXECUTION",
  "VALIDATING",
  "PREPROCESSING",
  "TRAINING",
  "MODEL_REGISTRATION",
  "EVALUATING",
  "QUALITY_GATE",
  "WAITING_FOR_REVIEW",
  "TERMINAL",
];

const TAB_META = {
  plugins: {
    title: "Plugins & Discovery",
    subtitle: "Discover installed Python plugins, inspect manifests, and manage lifecycle eligibility",
  },
  policies: {
    title: "Quality Gate Policies",
    subtitle: "Define immutable threshold rules or derive defaults from registered plugins",
  },
  users: {
    title: "Users & Roles",
    subtitle: "Manage user accounts and role assignments (ADMIN, ML_ENGINEER, REVIEWER)",
  },
  datasets: {
    title: "Datasets & Archive Upload",
    subtitle: "Manage dataset repositories and upload sealed .zip dataset versions",
  },
  workflows: {
    title: "Workflows & Execution",
    subtitle: "Compose pinned lifecycle runs, dispatch to background workers, and monitor stages",
  },
  reviews: {
    title: "Human Reviews",
    subtitle: "Inspect evaluation evidence, quality gate decisions, and submit approval decisions",
  },
  provenance: {
    title: "Provenance & Audit",
    subtitle: "Trace the 15-entity lifecycle DAG and append-only audit log",
  },
};

const state = {
  user: null,
  activeTab: null,
  availablePlugins: [],
  registeredPlugins: [],
  policies: [],
  users: [],
  datasets: [],
  datasetVersionsByDataset: new Map(),
  workflows: [],
  selectedWorkflowId: null,
  pollTimerId: null,
  reviewTasks: [],
  selectedReviewTaskId: null,
  selectedZipFile: null,
  provenanceRootType: "workflow",
  knownModels: new Map(),
  knownDecisions: new Map(),
};

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fmtDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? String(iso) : d.toLocaleString();
}

function showToast(message, variant = "info") {
  const container = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = `toast ${variant}`;
  el.textContent = message;
  container.appendChild(el);
  window.setTimeout(() => el.remove(), 4200);
}

function copyChip(value, display = null) {
  const raw = String(value ?? "");
  if (!raw) return "—";
  const label = display || `${raw.slice(0, 8)}…`;
  return `<button type="button" class="copy-btn" data-copy="${escapeHtml(raw)}" title="Copy ${escapeHtml(raw)}">${escapeHtml(label)}</button>`;
}

function emptyStateHtml(title, subtitle) {
  return `
    <div class="empty-state">
      <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M9 9h6M9 13h4"/></svg>
      <strong>${escapeHtml(title)}</strong>
      <span class="small">${escapeHtml(subtitle)}</span>
    </div>`;
}

function renderMetricBars(metrics, policy = null) {
  const entries = Object.entries(metrics || {});
  if (entries.length === 0) return "";
  const conditions = policy && Array.isArray(policy.conditions) ? policy.conditions : [];
  return entries
    .map(([name, rawVal]) => {
      const num = Number(rawVal);
      const isRatio = Number.isFinite(num) && num >= 0 && num <= 1;
      const pct = Number.isFinite(num) ? Math.max(0, Math.min(100, isRatio ? num * 100 : num)) : 0;
      const displayVal = Number.isFinite(num)
        ? isRatio
          ? `${(num * 100).toFixed(1)}% (${num})`
          : String(num)
        : String(rawVal);
      const cond = conditions.find((c) => c.metric === name);
      let barCls = "";
      let condHint = "";
      if (cond) {
        const sym = formatOperator(cond.operator);
        condHint = `Target ${sym} ${cond.threshold}`;
        const passed =
          (sym === ">=" && num >= cond.threshold) ||
          (sym === ">" && num > cond.threshold) ||
          (sym === "<=" && num <= cond.threshold) ||
          (sym === "<" && num < cond.threshold) ||
          (sym === "==" && num === cond.threshold);
        barCls = passed ? "ok" : "fail";
      }
      return `
        <div class="metric-card">
          <div class="metric-head">
            <span class="metric-name">${escapeHtml(name)}</span>
            <span class="metric-val mono">${escapeHtml(displayVal)}</span>
          </div>
          <div class="metric-track"><div class="metric-fill ${barCls}" style="width:${pct}%"></div></div>
          ${condHint ? `<span class="small muted">${escapeHtml(condHint)}</span>` : ""}
        </div>`;
    })
    .join("");
}

function statusPillClass(statusValue) {
  const val = String(statusValue || "").toUpperCase();
  if (
    [
      "ENABLED",
      "ACTIVE",
      "APPROVED",
      "APPROVE",
      "SUCCEEDED",
      "PASS",
      "VALID",
      "AVAILABLE",
      "RECORDED",
      "COMPLETED",
    ].includes(val)
  ) {
    return "pill-ok";
  }
  if (["WAITING_FOR_REVIEW", "PENDING", "QUEUED", "REGISTERED"].includes(val)) {
    return "pill-warn";
  }
  if (["IN_PROGRESS", "RUNNING", "ALL", "ANY"].includes(val) || /^V\d+$/.test(val)) {
    return "pill-info";
  }
  if (
    [
      "FAILED",
      "REJECTED",
      "REJECT",
      "GATE_FAILED",
      "VALIDATION_FAILED",
      "INVALID",
      "DISABLED",
    ].includes(val)
  ) {
    return "pill-danger";
  }
  return "pill-muted";
}

function sunSvg() {
  return '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>';
}

function moonSvg() {
  return '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
}

function applyTheme(theme) {
  const resolved = theme === "light" ? "light" : "dark";
  document.documentElement.dataset.theme = resolved;
  localStorage.setItem(THEME_STORAGE_KEY, resolved);
  const iconHtml = resolved === "dark" ? sunSvg() : moonSvg();
  const title = resolved === "dark" ? "Switch to Light mode" : "Switch to Dark mode";
  for (const id of ["toggle-theme-btn", "login-theme-btn"]) {
    const btn = document.getElementById(id);
    if (btn) {
      btn.innerHTML = iconHtml;
      btn.title = title;
      btn.setAttribute("aria-label", title);
    }
  }
}

function initTheme() {
  const saved = localStorage.getItem(THEME_STORAGE_KEY) || "dark";
  applyTheme(saved);
  for (const id of ["toggle-theme-btn", "login-theme-btn"]) {
    const btn = document.getElementById(id);
    if (btn) {
      btn.addEventListener("click", () => {
        const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
        applyTheme(next);
      });
    }
  }
}

function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove("hidden");
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add("hidden");
}

function stopPolling() {
  if (state.pollTimerId !== null) {
    window.clearInterval(state.pollTimerId);
    state.pollTimerId = null;
  }
}

function userHasRole(role) {
  return Boolean(state.user && Array.isArray(state.user.roles) && state.user.roles.includes(role));
}

function defaultTabForRoles(roles) {
  if (roles.includes("ADMIN")) return "plugins";
  if (roles.includes("ML_ENGINEER")) return "datasets";
  if (roles.includes("REVIEWER")) return "reviews";
  return "provenance";
}

function showLoginScreen(reason = "") {
  stopPolling();
  state.user = null;
  document.getElementById("app-shell").classList.add("hidden");
  document.getElementById("login-view").classList.remove("hidden");
  const errBox = document.getElementById("login-error");
  if (reason) {
    errBox.textContent = reason;
    errBox.classList.remove("hidden");
  } else {
    errBox.classList.add("hidden");
  }
  refreshReadinessPill();
}

function renderRoleShell() {
  document.getElementById("login-view").classList.add("hidden");
  document.getElementById("app-shell").classList.remove("hidden");

  document.getElementById("current-user-name").textContent = state.user.display_name;
  document.getElementById("current-user-username").textContent = `@${state.user.username}`;
  document.getElementById("current-user-roles").innerHTML = state.user.roles
    .map((r) => `<span class="pill pill-info">${escapeHtml(r)}</span>`)
    .join("");

  document.querySelectorAll(".nav-group[data-role-group]").forEach((group) => {
    const role = group.getAttribute("data-role-group");
    group.classList.toggle("hidden", !userHasRole(role));
  });
}

async function refreshReadinessPill() {
  const pill = document.getElementById("readiness-pill");
  if (!pill) return;
  try {
    const res = await getReadiness();
    pill.textContent = res.status === "ready" ? "API & DB Ready" : `API: ${res.status}`;
    pill.className = `pill ${res.status === "ready" ? "pill-ok" : "pill-warn"}`;
  } catch {
    pill.textContent = "API Status Unknown";
    pill.className = "pill pill-muted";
  }
}

function renderKpis(cards) {
  const el = document.getElementById("workspace-kpis");
  if (!el) return;
  if (!cards || cards.length === 0) {
    el.classList.add("hidden");
    el.innerHTML = "";
    return;
  }
  el.classList.remove("hidden");
  el.innerHTML = cards
    .map(
      ({ label, value, sub }) => `
      <div class="kpi-card">
        <span class="kpi-label">${escapeHtml(label)}</span>
        <span class="kpi-value">${escapeHtml(value)}</span>
        ${sub ? `<span class="kpi-sub">${escapeHtml(sub)}</span>` : ""}
      </div>`
    )
    .join("");
}

async function activateTab(tabName) {
  stopPolling();
  state.activeTab = tabName;

  document.querySelectorAll(".nav-item[data-tab]").forEach((btn) => {
    btn.classList.toggle("active", btn.getAttribute("data-tab") === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("hidden", panel.id !== `tab-${tabName}`);
  });

  const meta = TAB_META[tabName] || { title: tabName, subtitle: "" };
  document.getElementById("page-title").textContent = meta.title;
  document.getElementById("page-subtitle").textContent = meta.subtitle;

  await refreshTabData(tabName);
}

async function refreshTabData(tabName) {
  try {
    if (tabName === "plugins") await loadPluginsTab();
    else if (tabName === "policies") await loadPoliciesTab();
    else if (tabName === "users") await loadUsersTab();
    else if (tabName === "datasets") await loadDatasetsTab();
    else if (tabName === "workflows") await loadWorkflowsTab();
    else if (tabName === "reviews") await loadReviewsTab();
    else if (tabName === "provenance") await loadProvenanceTab();
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) return;
    showToast(err.message || "Failed to load data", "error");
  }
}

/* ==================== ADMIN: PLUGINS ==================== */

async function loadPluginsTab() {
  const [available, registered] = await Promise.all([
    listAvailablePlugins(false),
    listPlugins(),
  ]);
  state.availablePlugins = available;
  state.registeredPlugins = registered;

  const select = document.getElementById("available-plugin-select");
  if (available.length === 0) {
    select.innerHTML = '<option value="">No discoverable plugins found</option>';
  } else {
    select.innerHTML = available
      .map((p, idx) => {
        const tag = p.already_registered ? " [Registered]" : "";
        return `<option value="${idx}">${escapeHtml(p.plugin_id)}:${escapeHtml(p.version)} (${escapeHtml(p.domain_type)})${tag}</option>`;
      })
      .join("");
  }
  renderAvailablePluginPreview();

  const activeCount = registered.filter((p) => p.status === "ACTIVE").length;
  renderKpis([
    { label: "Discoverable", value: available.length, sub: "Installed packages" },
    { label: "Registered", value: registered.length, sub: "Pinned plugin versions" },
    { label: "Active", value: activeCount, sub: "Ready for workflows" },
    { label: "Disabled", value: registered.length - activeCount, sub: "Archived or paused" },
  ]);
  renderPluginsTable();
}

function renderPluginsTable() {
  const query = (document.getElementById("plugins-search")?.value || "").trim().toLowerCase();
  const filtered = state.registeredPlugins.filter(
    (p) =>
      !query ||
      p.plugin_id.toLowerCase().includes(query) ||
      p.name.toLowerCase().includes(query) ||
      p.domain_type.toLowerCase().includes(query)
  );
  document.getElementById("plugins-count").textContent = String(filtered.length);
  const wrap = document.getElementById("registered-plugins-list");
  if (filtered.length === 0) {
    wrap.innerHTML = emptyStateHtml(
      "No registered plugins",
      "Click '+ Register Plugin' to discover and register an installed domain plugin."
    );
    return;
  }
  wrap.innerHTML = `
    <table class="data-table">
      <thead>
        <tr>
          <th>Plugin</th>
          <th>Domain</th>
          <th>Capabilities</th>
          <th>Status</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>
        ${filtered
          .map(
            (p) => `
            <tr>
              <td>
                <div><strong>${escapeHtml(p.plugin_id)}</strong> <span class="mono muted">${escapeHtml(p.version)}</span></div>
                <div class="muted small">${escapeHtml(p.name)}</div>
              </td>
              <td><code>${escapeHtml(p.domain_type)}</code></td>
              <td>${p.capabilities.map((c) => `<span class="pill pill-muted">${escapeHtml(c)}</span>`).join(" ")}</td>
              <td><span class="pill ${statusPillClass(p.status)}">${escapeHtml(p.status)}</span></td>
              <td class="nowrap">
                <div class="inline-row">
                  ${
                    p.status !== "ACTIVE"
                      ? `<button type="button" class="btn btn-primary btn-sm" data-action="enable-plugin" data-id="${escapeHtml(p.id)}">Enable</button>`
                      : `<button type="button" class="btn btn-secondary btn-sm" data-action="disable-plugin" data-id="${escapeHtml(p.id)}">Disable</button>`
                  }
                  <button type="button" class="btn btn-secondary btn-sm" data-action="suggest-from-plugin" data-id="${escapeHtml(p.id)}">Suggest Policy</button>
                </div>
              </td>
            </tr>`
          )
          .join("")}
      </tbody>
    </table>`;
}

function renderAvailablePluginPreview() {
  const select = document.getElementById("available-plugin-select");
  const preview = document.getElementById("available-plugin-preview");
  const idx = Number(select.value);
  const plugin = state.availablePlugins[idx];
  if (!plugin) {
    preview.textContent = "Select a plugin to view metadata.";
    return;
  }
  preview.textContent = JSON.stringify(
    {
      plugin_id: plugin.plugin_id,
      version: plugin.version,
      domain_type: plugin.domain_type,
      capabilities: plugin.capabilities,
      artifact_ref: plugin.artifact_ref,
      artifact_hash: plugin.artifact_hash,
      already_registered: plugin.already_registered,
    },
    null,
    2
  );
}

/* ==================== ADMIN: POLICIES ==================== */

function addConditionRow(metric = "", operator = ">=", threshold = "0.8") {
  const container = document.getElementById("policy-conditions-container");
  const row = document.createElement("div");
  row.className = "condition-row";
  row.innerHTML = `
    <input type="text" class="cond-metric" placeholder="metric (e.g. accuracy)" value="${escapeHtml(metric)}" required />
    <select class="cond-operator">
      <option value=">=">&gt;=</option>
      <option value=">">&gt;</option>
      <option value="<=">&lt;=</option>
      <option value="<">&lt;</option>
      <option value="==">==</option>
    </select>
    <input type="number" step="any" class="cond-threshold" value="${escapeHtml(threshold)}" required />
    <button type="button" class="btn btn-secondary btn-sm remove-cond-btn" aria-label="Remove condition">&times;</button>
  `;
  row.querySelector(".cond-operator").value = formatOperator(operator);
  row.querySelector(".remove-cond-btn").addEventListener("click", () => {
    if (container.children.length > 1) row.remove();
  });
  container.appendChild(row);
}

async function loadPoliciesTab(prefillPluginId = null) {
  const [plugins, policies] = await Promise.all([listPlugins(), listPolicies()]);
  state.registeredPlugins = plugins;
  state.policies = policies;

  const pluginOptions = plugins
    .map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.plugin_id)}:${escapeHtml(p.version)}</option>`)
    .join("");
  document.getElementById("suggest-policy-plugin-select").innerHTML =
    pluginOptions || '<option value="">No registered plugins</option>';
  document.getElementById("policy-source-plugin").innerHTML =
    '<option value="">None (standalone policy)</option>' + pluginOptions;

  const condContainer = document.getElementById("policy-conditions-container");
  if (condContainer.children.length === 0) {
    addConditionRow("accuracy", ">=", "0.85");
  }

  if (prefillPluginId) {
    document.getElementById("suggest-policy-plugin-select").value = prefillPluginId;
    await applySuggestedPolicy(prefillPluginId);
    openModal("create-policy-modal");
  }

  const activePolicies = policies.filter((p) => p.status === "ACTIVE").length;
  renderKpis([
    { label: "Total Policies", value: policies.length, sub: "Immutable rule sets" },
    { label: "Active", value: activePolicies, sub: "Selectable in workflows" },
    { label: "Disabled", value: policies.length - activePolicies, sub: "Retired policies" },
    { label: "Plugins", value: plugins.length, sub: "Available for Suggest" },
  ]);
  renderPoliciesTable();
}

function renderPoliciesTable() {
  const query = (document.getElementById("policies-search")?.value || "").trim().toLowerCase();
  const filtered = state.policies.filter(
    (pol) =>
      !query ||
      pol.policy_key.toLowerCase().includes(query) ||
      pol.conditions.some((c) => c.metric.toLowerCase().includes(query))
  );
  document.getElementById("policies-count").textContent = String(filtered.length);
  const wrap = document.getElementById("policies-list");
  if (filtered.length === 0) {
    wrap.innerHTML = emptyStateHtml(
      "No quality policies",
      "Create a policy or use 'Suggest Defaults' from any registered plugin."
    );
    return;
  }
  wrap.innerHTML = `
    <table class="data-table">
      <thead>
        <tr>
          <th>Policy Key</th>
          <th>Rule</th>
          <th>Conditions</th>
          <th>Status</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody>
        ${filtered
          .map(
            (pol) => `
            <tr>
              <td><strong>${escapeHtml(pol.policy_key)}</strong> <span class="mono muted">${escapeHtml(pol.version)}</span></td>
              <td><span class="pill pill-info">${escapeHtml(pol.combination_rule)}</span></td>
              <td>${pol.conditions
                .map(
                  (c) =>
                    `<span class="pill pill-muted mono">${escapeHtml(c.metric)} ${escapeHtml(formatOperator(c.operator))} ${escapeHtml(c.threshold)}</span>`
                )
                .join(" ")}</td>
              <td><span class="pill ${statusPillClass(pol.status)}">${escapeHtml(pol.status)}</span></td>
              <td>
                ${
                  pol.status === "ACTIVE"
                    ? `<button type="button" class="btn btn-secondary btn-sm" data-action="disable-policy" data-id="${escapeHtml(pol.id)}">Disable</button>`
                    : '<span class="muted small">—</span>'
                }
              </td>
            </tr>`
          )
          .join("")}
      </tbody>
    </table>`;
}

async function applySuggestedPolicy(pluginRegistrationId) {
  if (!pluginRegistrationId) return;
  const suggestion = await getRecommendedPolicy(pluginRegistrationId);
  document.getElementById("policy-key").value = suggestion.policy_key;
  document.getElementById("policy-version").value = suggestion.version;
  document.getElementById("policy-source-plugin").value = suggestion.plugin_registration_id;
  document.getElementById("policy-combination-rule").value = suggestion.combination_rule;
  const condContainer = document.getElementById("policy-conditions-container");
  condContainer.innerHTML = "";
  for (const cond of suggestion.conditions) {
    addConditionRow(cond.metric, cond.operator, String(cond.threshold));
  }
  showToast(`Loaded recommended policy from ${suggestion.plugin_id}`, "success");
}

/* ==================== ADMIN: USERS ==================== */

async function loadUsersTab() {
  const users = await listUsers();
  state.users = users;
  const activeUsers = users.filter((u) => u.is_active).length;
  const adminUsers = users.filter((u) => u.roles.includes("ADMIN")).length;
  renderKpis([
    { label: "Total Users", value: users.length, sub: "Provisioned accounts" },
    { label: "Active", value: activeUsers, sub: "Enabled login access" },
    { label: "Admins", value: adminUsers, sub: "Governance operators" },
    { label: "Inactive", value: users.length - activeUsers, sub: "Suspended accounts" },
  ]);
  renderUsersTable();
}

function renderUsersTable() {
  const query = (document.getElementById("users-search")?.value || "").trim().toLowerCase();
  const filtered = state.users.filter(
    (u) =>
      !query ||
      u.username.toLowerCase().includes(query) ||
      u.display_name.toLowerCase().includes(query) ||
      u.email.toLowerCase().includes(query)
  );
  document.getElementById("users-count").textContent = String(filtered.length);
  const wrap = document.getElementById("users-list");
  if (filtered.length === 0) {
    wrap.innerHTML = emptyStateHtml("No users found", "Adjust your search or create a new user account.");
    return;
  }
  wrap.innerHTML = `
    <table class="data-table">
      <thead>
        <tr>
          <th>User</th>
          <th>Email</th>
          <th>Roles</th>
          <th>Status</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody>
        ${filtered
          .map(
            (u) => `
            <tr>
              <td>
                <div><strong>${escapeHtml(u.display_name)}</strong></div>
                <div class="muted small mono">@${escapeHtml(u.username)}</div>
              </td>
              <td class="muted">${escapeHtml(u.email)}</td>
              <td>${u.roles.map((r) => `<span class="pill pill-info">${escapeHtml(r)}</span>`).join(" ")}</td>
              <td><span class="pill ${u.is_active ? "pill-ok" : "pill-danger"}">${u.is_active ? "ACTIVE" : "INACTIVE"}</span></td>
              <td><button type="button" class="btn btn-secondary btn-sm" data-action="edit-user" data-id="${escapeHtml(u.id)}">Edit</button></td>
            </tr>`
          )
          .join("")}
      </tbody>
    </table>`;
}

function openEditUserModal(userId) {
  const user = state.users.find((u) => u.id === userId);
  if (!user) return;
  document.getElementById("edit-user-id").value = user.id;
  document.getElementById("edit-user-display").value = user.display_name;
  document.getElementById("edit-user-active").checked = Boolean(user.is_active);
  document.getElementById("edit-user-password").value = "";
  document.querySelectorAll('#edit-user-roles input[type="checkbox"]').forEach((cb) => {
    cb.checked = user.roles.includes(cb.value);
  });
  openModal("edit-user-modal");
}

/* ==================== ML_ENGINEER: DATASETS ==================== */

async function loadDatasetsTab() {
  const datasets = await listDatasets();
  state.datasets = datasets;

  const select = document.getElementById("upload-dataset-select");
  select.innerHTML = datasets.length
    ? datasets.map((d) => `<option value="${escapeHtml(d.id)}">${escapeHtml(d.name)}</option>`).join("")
    : '<option value="">Create a dataset first</option>';

  const versionsPairs = await Promise.all(
    datasets.map(async (d) => [d.id, await listDatasetVersions(d.id)])
  );
  state.datasetVersionsByDataset = new Map(versionsPairs);

  let totalVersions = 0;
  for (const list of state.datasetVersionsByDataset.values()) {
    totalVersions += list.length;
  }
  renderKpis([
    { label: "Datasets", value: datasets.length, sub: "Registered repositories" },
    { label: "Sealed Versions", value: totalVersions, sub: "SHA-256 verified" },
  ]);
  renderDatasetsList();
}

function renderDatasetsList() {
  const query = (document.getElementById("datasets-search")?.value || "").trim().toLowerCase();
  const filtered = state.datasets.filter(
    (d) =>
      !query ||
      d.name.toLowerCase().includes(query) ||
      (d.description || "").toLowerCase().includes(query)
  );
  document.getElementById("datasets-count").textContent = String(filtered.length);
  const listEl = document.getElementById("datasets-list");
  if (filtered.length === 0) {
    listEl.innerHTML = emptyStateHtml(
      "No datasets yet",
      "Click '+ Create Dataset' and then upload a .zip dataset version."
    );
    return;
  }

  listEl.innerHTML = filtered
    .map((ds) => {
      const versions = state.datasetVersionsByDataset.get(ds.id) || [];
      const versionRows = versions.length
        ? `<div class="version-grid">${versions
            .map(
              (v) => `
              <div class="version-chip">
                <div class="inline-between">
                  <strong>v${escapeHtml(v.version)}</strong>
                  ${copyChip(v.id, v.id.slice(0, 8))}
                </div>
                <div class="small muted">Manifest: <code>${escapeHtml(v.manifest_ref)}</code></div>
                <div class="inline-between small muted">
                  <span>SHA-256</span>
                  ${copyChip(v.content_identity, `${v.content_identity.slice(0, 14)}…`)}
                </div>
              </div>`
            )
            .join("")}</div>`
        : '<div class="muted small">No sealed versions uploaded yet.</div>';

      return `
        <div class="dataset-repo">
          <div class="inline-between">
            <div>
              <strong>${escapeHtml(ds.name)}</strong>
              <span class="muted small"> &bull; ${escapeHtml(ds.description || "No description")}</span>
            </div>
            <div class="inline-row">
              <span class="pill pill-muted">${versions.length} version(s)</span>
              <button type="button" class="btn btn-secondary btn-sm" data-action="upload-to-dataset" data-id="${escapeHtml(ds.id)}">+ Upload .zip</button>
            </div>
          </div>
          ${versionRows}
        </div>`;
    })
    .join("");
}

/* ==================== ML_ENGINEER: WORKFLOWS ==================== */

async function loadWorkflowsTab() {
  const stateFilter = document.getElementById("workflow-state-filter").value;
  const [datasets, plugins, policies, workflows] = await Promise.all([
    listDatasets(),
    listPlugins(),
    listPolicies(),
    listWorkflows(stateFilter),
  ]);
  state.datasets = datasets;
  state.registeredPlugins = plugins;
  state.policies = policies;
  state.workflows = workflows;

  const allVersions = [];
  const versionLists = await Promise.all(datasets.map((d) => listDatasetVersions(d.id)));
  datasets.forEach((d, idx) => {
    for (const v of versionLists[idx]) {
      allVersions.push({ datasetName: d.name, version: v });
    }
  });

  const versionOptions = allVersions.length
    ? allVersions
        .map(
          ({ datasetName, version }) =>
            `<option value="${escapeHtml(version.id)}">${escapeHtml(datasetName)} v${escapeHtml(version.version)} (${escapeHtml(version.id.slice(0, 8))})</option>`
        )
        .join("")
    : '<option value="">Upload a dataset version first</option>';

  document.getElementById("wf-source-version").innerHTML = versionOptions;
  document.getElementById("wf-eval-version").innerHTML = versionOptions;

  const enabledPlugins = plugins.filter((p) => p.status === "ACTIVE");
  document.getElementById("wf-plugin").innerHTML = enabledPlugins.length
    ? enabledPlugins
        .map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.plugin_id)}:${escapeHtml(p.version)}</option>`)
        .join("")
    : '<option value="">No ACTIVE plugins available</option>';

  const activePolicies = policies.filter((p) => p.status === "ACTIVE");
  document.getElementById("wf-policy").innerHTML = activePolicies.length
    ? activePolicies
        .map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.policy_key)}:${escapeHtml(p.version)}</option>`)
        .join("")
    : '<option value="">No ACTIVE policies available</option>';

  renderKpis([
    { label: "Workflows", value: workflows.length, sub: stateFilter ? `Filter: ${stateFilter}` : "All lifecycle runs" },
    { label: "Waiting Review", value: workflows.filter((w) => w.state === "WAITING_FOR_REVIEW").length, sub: "Gate passed" },
    { label: "Approved", value: workflows.filter((w) => w.state === "APPROVED").length, sub: "Production ready" },
    { label: "Failed / Rejected", value: workflows.filter((w) => ["FAILED", "GATE_FAILED", "VALIDATION_FAILED", "REJECTED"].includes(w.state)).length, sub: "Needs inspection" },
  ]);

  renderWorkflowsList();
  if (state.selectedWorkflowId) {
    await inspectWorkflow(state.selectedWorkflowId);
  }
}

function renderWorkflowsList() {
  const wrap = document.getElementById("workflows-list");
  if (state.workflows.length === 0) {
    wrap.innerHTML = emptyStateHtml(
      "No workflows found",
      "Click '+ New Workflow' to pin datasets, a plugin, and a quality policy."
    );
    return;
  }
  wrap.innerHTML = `
    <table class="data-table">
      <thead>
        <tr>
          <th>Workflow ID</th>
          <th>State</th>
          <th>Created</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>
        ${state.workflows
          .map(
            (wf) => `
            <tr class="${wf.id === state.selectedWorkflowId ? "selected" : ""}">
              <td class="mono">${copyChip(wf.id, wf.id)}</td>
              <td><span class="pill ${statusPillClass(wf.state)}">${escapeHtml(wf.state)}</span></td>
              <td class="muted nowrap">${escapeHtml(fmtDate(wf.created_at))}</td>
              <td class="nowrap">
                <div class="inline-row">
                  <button type="button" class="btn btn-primary btn-sm" data-action="inspect-workflow" data-id="${escapeHtml(wf.id)}">Inspect &amp; Run</button>
                  <button type="button" class="btn btn-secondary btn-sm" data-action="view-provenance" data-id="${escapeHtml(wf.id)}">Provenance</button>
                </div>
              </td>
            </tr>`
          )
          .join("")}
      </tbody>
    </table>`;
}

async function inspectWorkflow(workflowId) {
  state.selectedWorkflowId = workflowId;
  renderWorkflowsList();
  const card = document.getElementById("workflow-inspector-card");
  card.classList.remove("hidden");
  document.getElementById("inspector-workflow-id").textContent = workflowId;

  const [wf, stageView] = await Promise.all([getWorkflow(workflowId), getWorkflowStage(workflowId)]);

  let job = null;
  try {
    job = await getWorkflowJob(workflowId);
  } catch (err) {
    if (!(err instanceof ApiError && err.status === 404)) throw err;
  }

  const jobPill = document.getElementById("inspector-job-status");
  const errBox = document.getElementById("inspector-job-error");
  if (job) {
    jobPill.textContent = `Job: ${job.status}`;
    jobPill.className = `pill ${statusPillClass(job.status)}`;
    if (job.error_message) {
      errBox.textContent = job.error_message;
      errBox.classList.remove("hidden");
    } else {
      errBox.classList.add("hidden");
    }
  } else {
    jobPill.textContent = "Job: NONE";
    jobPill.className = "pill pill-muted";
    errBox.classList.add("hidden");
  }

  const activeIdx = WORKFLOW_STAGES.indexOf(stageView.display_stage);
  document.getElementById("stage-stepper").innerHTML = WORKFLOW_STAGES.map((stage, idx) => {
    const cls = idx < activeIdx ? "done" : idx === activeIdx ? "active" : "";
    return `<div class="step-node ${cls}">${escapeHtml(stage)}</div>`;
  }).join("");

  const runBtn = document.getElementById("run-async-btn");
  runBtn.disabled = wf.state !== "CREATED" || (job && ["QUEUED", "RUNNING"].includes(job.status));

  let provenance = null;
  try {
    provenance = await getWorkflowProvenance(workflowId);
  } catch {
    provenance = null;
  }

  const summary = document.getElementById("inspector-gate-summary");
  summary.innerHTML = [
    ["Workflow State", wf.state],
    ["Display Stage", stageView.display_stage],
    ["Plugin", provenance?.plugin_registration ? `${provenance.plugin_registration.plugin_id}:${provenance.plugin_registration.version}` : "—"],
    ["Quality Gate", provenance?.quality_gate_result ? provenance.quality_gate_result.decision : "—"],
  ]
    .map(
      ([label, val]) =>
        `<div class="kv-card"><div class="kv-label">${escapeHtml(label)}</div><div class="kv-value mono">${escapeHtml(val)}</div></div>`
    )
    .join("");

  const metricsEl = document.getElementById("inspector-metric-bars");
  if (provenance && provenance.evaluation_result && provenance.evaluation_result.metrics) {
    metricsEl.innerHTML = renderMetricBars(
      provenance.evaluation_result.metrics,
      provenance.quality_gate_policy
    );
    metricsEl.classList.remove("hidden");
  } else {
    metricsEl.innerHTML = "";
    metricsEl.classList.add("hidden");
  }

  if (job && ["QUEUED", "RUNNING"].includes(job.status)) {
    startWorkflowPolling(workflowId);
  } else {
    stopPolling();
  }
}

function startWorkflowPolling(workflowId) {
  stopPolling();
  state.pollTimerId = window.setInterval(async () => {
    if (state.activeTab !== "workflows" || state.selectedWorkflowId !== workflowId) {
      stopPolling();
      return;
    }
    try {
      await inspectWorkflow(workflowId);
      const refreshed = await listWorkflows(document.getElementById("workflow-state-filter").value);
      state.workflows = refreshed;
      renderWorkflowsList();
    } catch {
      stopPolling();
    }
  }, 1500);
}

/* ==================== REVIEWER ==================== */

async function refreshPendingReviewsBadge() {
  if (!userHasRole("REVIEWER")) return;
  try {
    const tasks = await listReviewTasks();
    const badge = document.getElementById("pending-reviews-badge");
    if (tasks.length > 0) {
      badge.textContent = String(tasks.length);
      badge.classList.remove("hidden");
    } else {
      badge.classList.add("hidden");
    }
  } catch {
    // Ignore badge background check failures
  }
}

async function loadReviewsTab() {
  const tasks = await listReviewTasks();
  state.reviewTasks = tasks;
  document.getElementById("reviews-count").textContent = String(tasks.length);
  renderKpis([
    { label: "Pending Queue", value: tasks.length, sub: "Awaiting human decision" },
    { label: "Selected Task", value: state.selectedReviewTaskId ? state.selectedReviewTaskId.slice(0, 8) : "None", sub: "Active evidence panel" },
  ]);
  await refreshPendingReviewsBadge();

  const listEl = document.getElementById("review-tasks-list");
  if (tasks.length === 0) {
    listEl.innerHTML = '<p class="muted">No pending review tasks in queue.</p>';
    document.getElementById("review-detail-panel").classList.add("hidden");
    document.getElementById("review-detail-empty").classList.remove("hidden");
    return;
  }

  listEl.innerHTML = tasks
    .map(
      (t) => `
      <div class="list-item ${t.id === state.selectedReviewTaskId ? "selected" : ""}">
        <div class="inline-between">
          <strong class="mono small">${escapeHtml(t.id.slice(0, 8))}…</strong>
          <span class="pill ${statusPillClass(t.status)}">${escapeHtml(t.status)}</span>
        </div>
        <div class="muted small">Created: ${escapeHtml(fmtDate(t.created_at))}</div>
        <div>
          <button type="button" class="btn btn-primary btn-sm" data-action="open-review" data-id="${escapeHtml(t.id)}">Inspect Evidence</button>
        </div>
      </div>`
    )
    .join("");
}

async function openReviewDetail(reviewTaskId) {
  state.selectedReviewTaskId = reviewTaskId;
  const detail = await getReviewTaskDetail(reviewTaskId);
  document.getElementById("selected-review-badge").textContent = reviewTaskId.slice(0, 8);
  document.getElementById("review-detail-empty").classList.add("hidden");
  document.getElementById("review-detail-panel").classList.remove("hidden");

  document.getElementById("review-metric-bars").innerHTML = renderMetricBars(
    detail.evaluation_result.metrics,
    detail.quality_gate_policy
  );

  const entries = [
    ["Workflow ID", copyChip(detail.workflow_id, detail.workflow_id)],
    ["Plugin", escapeHtml(`${detail.plugin_registration.plugin_id}:${detail.plugin_registration.version}`)],
    ["Policy", escapeHtml(`${detail.quality_gate_policy.policy_key}:${detail.quality_gate_policy.version}`)],
    ["Gate Decision", `<span class="pill ${statusPillClass(detail.quality_gate_result.decision)}">${escapeHtml(detail.quality_gate_result.decision)}</span>`],
    ["Model Version", copyChip(detail.model_version.id, detail.model_version.id)],
    ["Source Dataset", `v${escapeHtml(detail.source_dataset_version.version)} (${escapeHtml(detail.source_dataset_version.content_identity.slice(0, 12))})`],
    ["Eval Dataset", `v${escapeHtml(detail.evaluation_dataset_version.version)} (${escapeHtml(detail.evaluation_dataset_version.content_identity.slice(0, 12))})`],
  ];

  document.getElementById("review-evidence-summary").innerHTML = entries
    .map(
      ([k, valHtml]) =>
        `<div class="kv-card"><div class="kv-label">${escapeHtml(k)}</div><div class="kv-value mono">${valHtml}</div></div>`
    )
    .join("");

  await loadReviewsTab();
}

/* ==================== PROVENANCE & AUDIT ==================== */

function populateProvenanceQuickSelect(selectedId = null) {
  const select = document.getElementById("provenance-workflow-select");
  const selectLabel = document.getElementById("provenance-select-label");
  const uuidLabel = document.getElementById("provenance-uuid-label");
  const uuidInput = document.getElementById("provenance-workflow-id");
  if (!select) return;

  if (state.provenanceRootType === "model") {
    if (selectLabel) selectLabel.textContent = "Select Known Model Version";
    if (uuidLabel) uuidLabel.textContent = "Model Version UUID";
    if (uuidInput) uuidInput.placeholder = "Paste model_version_id UUID...";
    const entries = Array.from(state.knownModels.values());
    select.innerHTML = entries.length
      ? '<option value="">-- Choose a known model --</option>' +
        entries
          .map(
            (m) =>
              `<option value="${escapeHtml(m.id)}">${escapeHtml(m.id.slice(0, 8))}… (${escapeHtml(m.label)})</option>`
          )
          .join("")
      : '<option value="">Inspect a workflow first or paste UUID</option>';
    if (selectedId && entries.some((m) => m.id === selectedId)) {
      select.value = selectedId;
    }
    return;
  }

  if (state.provenanceRootType === "review_decision") {
    if (selectLabel) selectLabel.textContent = "Select Known Review Decision";
    if (uuidLabel) uuidLabel.textContent = "Review Decision UUID";
    if (uuidInput) uuidInput.placeholder = "Paste review_decision_id UUID...";
    const entries = Array.from(state.knownDecisions.values());
    select.innerHTML = entries.length
      ? '<option value="">-- Choose a known decision --</option>' +
        entries
          .map(
            (d) =>
              `<option value="${escapeHtml(d.id)}">${escapeHtml(d.decision)} &bull; ${escapeHtml(d.id.slice(0, 8))}…</option>`
          )
          .join("")
      : '<option value="">Inspect a workflow first or paste UUID</option>';
    if (selectedId && entries.some((d) => d.id === selectedId)) {
      select.value = selectedId;
    }
    return;
  }

  if (selectLabel) selectLabel.textContent = "Select Workflow";
  if (uuidLabel) uuidLabel.textContent = "Workflow UUID";
  if (uuidInput) uuidInput.placeholder = "Paste workflow_id UUID...";
  select.innerHTML = state.workflows.length
    ? '<option value="">-- Choose a workflow --</option>' +
      state.workflows
        .map(
          (wf) =>
            `<option value="${escapeHtml(wf.id)}">${escapeHtml(wf.state)} &bull; ${escapeHtml(wf.id)} (${escapeHtml(fmtDate(wf.created_at))})</option>`
        )
        .join("")
    : '<option value="">No workflows recorded yet</option>';
  if (selectedId && state.workflows.some((wf) => wf.id === selectedId)) {
    select.value = selectedId;
  }
}

function updateProvenanceKpis(auditCount = null) {
  const count = auditCount ?? Number(document.getElementById("audit-events-count")?.textContent || "0");
  renderKpis([
    { label: "Tracked Workflows", value: state.workflows.length, sub: "Lineage roots" },
    { label: "Approved", value: state.workflows.filter((w) => w.state === "APPROVED").length, sub: "Completed governance" },
    { label: "Audit Events", value: count, sub: "Latest query results" },
    { label: "Root Mode", value: state.provenanceRootType.toUpperCase(), sub: "Workflow / Model / Decision" },
  ]);
}

function setProvenanceRootType(rootType) {
  state.provenanceRootType = rootType;
  document.querySelectorAll("#provenance-root-tabs .seg-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.getAttribute("data-root") === rootType);
  });
  document.getElementById("provenance-workflow-id").value = "";
  populateProvenanceQuickSelect();
  updateProvenanceKpis();
}

function cacheKnownRootsFromDag(dag) {
  if (!dag || typeof dag !== "object") return;
  if (dag.model_version?.id) {
    state.knownModels.set(dag.model_version.id, {
      id: dag.model_version.id,
      label: dag.plugin_registration
        ? `${dag.plugin_registration.plugin_id}:${dag.plugin_registration.version}`
        : "model",
    });
  }
  if (dag.review_decision?.id) {
    state.knownDecisions.set(dag.review_decision.id, {
      id: dag.review_decision.id,
      decision: dag.review_decision.decision,
    });
  }
}

async function preloadKnownProvenanceRoots(workflows) {
  const candidates = workflows
    .filter((wf) =>
      ["WAITING_FOR_REVIEW", "APPROVED", "REJECTED", "GATE_FAILED"].includes(wf.state)
    )
    .slice(0, 25);
  if (candidates.length === 0) return;
  const results = await Promise.allSettled(
    candidates.map((wf) => getWorkflowProvenance(wf.id))
  );
  for (const res of results) {
    if (res.status === "fulfilled") {
      cacheKnownRootsFromDag(res.value);
    }
  }
  populateProvenanceQuickSelect(
    document.getElementById("provenance-workflow-id")?.value.trim() || null
  );
}

async function loadProvenanceTab() {
  const [workflows, events] = await Promise.all([listWorkflows(), loadAuditEventsPanel()]);
  state.workflows = workflows;
  updateProvenanceKpis(events.length);
  populateProvenanceQuickSelect(document.getElementById("provenance-workflow-id")?.value.trim() || null);
  await preloadKnownProvenanceRoots(workflows);
}

async function inspectProvenanceWorkflow(targetId, rootType = state.provenanceRootType) {
  const dag =
    rootType === "model"
      ? await getModelProvenance(targetId)
      : rootType === "review_decision"
        ? await getReviewDecisionProvenance(targetId)
        : await getWorkflowProvenance(targetId);

  cacheKnownRootsFromDag(dag);
  populateProvenanceQuickSelect(targetId);
  updateProvenanceKpis();

  const shortId = (val) => (val ? `${String(val).slice(0, 8)}…` : "—");
  const shortHash = (val) => (val ? String(val).slice(0, 16) : "—");
  const metricsText = dag.evaluation_result
    ? Object.entries(dag.evaluation_result.metrics || {})
        .map(([k, v]) => `${k}: ${typeof v === "number" ? Number(v.toFixed(4)) : v}`)
        .join(", ")
    : "—";

  const groups = [
    {
      title: "1. Pinned Context & Governance Rules",
      stepTag: "5 entities",
      cards: [
        {
          label: "Workflow",
          isRoot: rootType === "workflow",
          badge: dag.workflow?.state || "—",
          title: shortId(dag.workflow?.id),
          copyId: dag.workflow?.id || "",
          rows: [
            ["Actor", shortId(dag.workflow?.initiated_by), dag.workflow?.initiated_by],
            ["Created", fmtDate(dag.workflow?.created_at)],
            ["Completed", fmtDate(dag.workflow?.completed_at)],
          ],
        },
        {
          label: "Source Dataset",
          badge: dag.source_dataset_version ? `v${dag.source_dataset_version.version}` : "—",
          title: shortId(dag.source_dataset_version?.id),
          copyId: dag.source_dataset_version?.id || "",
          rows: [
            ["SHA-256", shortHash(dag.source_dataset_version?.content_identity), dag.source_dataset_version?.content_identity],
            ["Created", fmtDate(dag.source_dataset_version?.created_at)],
          ],
        },
        {
          label: "Evaluation Dataset",
          badge: dag.evaluation_dataset_version ? `v${dag.evaluation_dataset_version.version}` : "—",
          title: shortId(dag.evaluation_dataset_version?.id),
          copyId: dag.evaluation_dataset_version?.id || "",
          rows: [
            ["SHA-256", shortHash(dag.evaluation_dataset_version?.content_identity), dag.evaluation_dataset_version?.content_identity],
            ["Created", fmtDate(dag.evaluation_dataset_version?.created_at)],
          ],
        },
        {
          label: "Plugin",
          badge: dag.plugin_registration?.status || "—",
          title: dag.plugin_registration
            ? `${dag.plugin_registration.plugin_id}:${dag.plugin_registration.version}`
            : "—",
          rows: [
            ["Domain", dag.plugin_registration?.domain_type || "—"],
            ["Hash", shortHash(dag.plugin_registration?.artifact_hash), dag.plugin_registration?.artifact_hash],
          ],
        },
        {
          label: "Quality Policy",
          badge: dag.quality_gate_policy?.combination_rule || "—",
          title: dag.quality_gate_policy
            ? `${dag.quality_gate_policy.policy_key}:${dag.quality_gate_policy.version}`
            : "—",
          rows: (dag.quality_gate_policy?.conditions || []).map((c) => [
            c.metric,
            `${formatOperator(c.operator)} ${c.threshold}`,
          ]),
        },
      ],
    },
    {
      title: "2. Data & Model Execution Pipeline",
      stepTag: "5 entities",
      cards: [
        {
          label: "Validation",
          badge: dag.validation_result ? (dag.validation_result.valid ? "VALID" : "INVALID") : "NONE",
          title: dag.validation_result?.summary || "Not recorded",
          rows: [["At", fmtDate(dag.validation_result?.created_at)]],
        },
        {
          label: "Preprocessing",
          badge: dag.preprocessing_operation?.status || "SKIPPED",
          title: dag.preprocessing_operation ? shortId(dag.preprocessing_operation.id) : "Disabled / Skipped",
          copyId: dag.preprocessing_operation?.id || "",
          rows: dag.preprocessing_operation
            ? [["Completed", fmtDate(dag.preprocessing_operation.completed_at)]]
            : [],
        },
        {
          label: "Prepared Artifact",
          badge: dag.prepared_data_artifact ? "AVAILABLE" : "NONE",
          title: dag.prepared_data_artifact ? shortId(dag.prepared_data_artifact.id) : "No prepared artifact",
          copyId: dag.prepared_data_artifact?.id || "",
          rows: dag.prepared_data_artifact
            ? [["Hash", shortHash(dag.prepared_data_artifact.artifact_hash), dag.prepared_data_artifact.artifact_hash]]
            : [],
        },
        {
          label: "Training Run",
          badge: dag.training_run?.status || "NONE",
          title: shortId(dag.training_run?.id),
          copyId: dag.training_run?.id || "",
          rows: [["Completed", fmtDate(dag.training_run?.completed_at)]],
        },
        {
          label: "Model Version",
          isRoot: rootType === "model",
          badge: dag.model_version ? "REGISTERED" : "NONE",
          title: shortId(dag.model_version?.id),
          copyId: dag.model_version?.id || "",
          traceType: dag.model_version?.id ? "model" : null,
          traceId: dag.model_version?.id || null,
          rows: dag.model_version
            ? [
                ["Hash", shortHash(dag.model_version.artifact_hash), dag.model_version.artifact_hash],
                ["Created", fmtDate(dag.model_version.created_at)],
              ]
            : [],
        },
      ],
    },
    {
      title: "3. Evaluation, Quality Gate & Human Governance",
      stepTag: "5 entities",
      cards: [
        {
          label: "Evaluation Run",
          badge: dag.evaluation_run?.status || "NONE",
          title: shortId(dag.evaluation_run?.id),
          copyId: dag.evaluation_run?.id || "",
          rows: [["Completed", fmtDate(dag.evaluation_run?.completed_at)]],
        },
        {
          label: "Evaluation Result",
          badge: dag.evaluation_result ? "RECORDED" : "NONE",
          title: metricsText,
          rows: [["Summary", dag.evaluation_result?.summary || "—", dag.evaluation_result?.summary || ""]],
        },
        {
          label: "Quality Gate",
          badge: dag.quality_gate_result?.decision || "NONE",
          title: shortId(dag.quality_gate_result?.id),
          copyId: dag.quality_gate_result?.id || "",
          rows: [["Evaluated", fmtDate(dag.quality_gate_result?.evaluated_at)]],
        },
        {
          label: "Review Task",
          badge: dag.review_task?.status || "NONE",
          title: shortId(dag.review_task?.id),
          copyId: dag.review_task?.id || "",
          rows: [
            ["Created", fmtDate(dag.review_task?.created_at)],
            ["Completed", fmtDate(dag.review_task?.completed_at)],
          ],
        },
        {
          label: "Review Decision",
          isRoot: rootType === "review_decision",
          badge: dag.review_decision?.decision || "PENDING",
          title: dag.review_decision?.comment || "No comment",
          copyId: dag.review_decision?.id || "",
          traceType: dag.review_decision?.id ? "review_decision" : null,
          traceId: dag.review_decision?.id || null,
          rows: dag.review_decision
            ? [
                ["Reviewer", shortId(dag.review_decision.reviewer_id), dag.review_decision.reviewer_id],
                ["Decided", fmtDate(dag.review_decision.decided_at)],
              ]
            : [],
        },
      ],
    },
  ];

  document.getElementById("provenance-dag-cards").innerHTML = groups
    .map(
      (group, idx) => `
      ${idx > 0 ? '<div class="dag-connector">&#8595; next stage</div>' : ""}
      <div class="dag-stage-group">
        <div class="dag-stage-header">
          <span class="dag-stage-title">${escapeHtml(group.title)}</span>
          <span class="pill pill-muted">${escapeHtml(group.stepTag)}</span>
        </div>
        <div class="dag-stage-grid">
          ${group.cards
            .map((card) => {
              const rowsHtml =
                card.rows && card.rows.length
                  ? `<div class="dag-kv-list">${card.rows
                      .map(
                        ([k, v, tip]) => `
                        <div class="dag-kv-row">
                          <span class="dag-kv-k">${escapeHtml(k)}</span>
                          <span class="dag-kv-v mono" title="${escapeHtml(tip || v)}">${escapeHtml(v ?? "—")}</span>
                        </div>`
                      )
                      .join("")}</div>`
                  : "";
              const titleHtml = card.copyId
                ? copyChip(card.copyId, card.title)
                : `<div class="dag-card-title mono" title="${escapeHtml(card.title)}">${escapeHtml(card.title)}</div>`;
              const traceBtn =
                card.traceType && card.traceId
                  ? `<button type="button" class="dag-trace-btn" data-trace-type="${escapeHtml(card.traceType)}" data-trace-id="${escapeHtml(card.traceId)}">Trace from here &rarr;</button>`
                  : "";
              return `
              <div class="dag-card ${card.isRoot ? "dag-card-root" : ""}">
                <div class="dag-card-head">
                  <span class="kv-label">${escapeHtml(card.label)}</span>
                  <div class="inline-row">
                    ${card.isRoot ? '<span class="pill pill-info">ROOT</span>' : ""}
                    <span class="pill ${statusPillClass(card.badge)}">${escapeHtml(card.badge)}</span>
                  </div>
                </div>
                ${titleHtml}
                ${rowsHtml}
                ${traceBtn}
              </div>`;
            })
            .join("")}
        </div>
      </div>`
    )
    .join("");
  document.getElementById("provenance-raw-json").textContent = JSON.stringify(dag, null, 2);
}

async function loadAuditEventsPanel() {
  const targetType = document.getElementById("audit-target-type").value;
  const eventType = document.getElementById("audit-event-type").value;
  const actorId = document.getElementById("audit-actor-id").value;
  const events = await listAuditEvents(targetType, eventType, actorId);
  document.getElementById("audit-events-count").textContent = String(events.length);
  const listEl = document.getElementById("audit-events-list");
  if (events.length === 0) {
    listEl.innerHTML = emptyStateHtml("No audit events matched", "Try clearing filters to view all recorded events.");
    return events;
  }
  listEl.innerHTML = `
    <div class="audit-table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Event Type</th>
            <th>Target Type</th>
            <th>Target ID</th>
            <th>Timestamp</th>
          </tr>
        </thead>
        <tbody>
          ${events
            .map(
              (ev) => `
              <tr>
                <td><span class="pill pill-muted">${escapeHtml(ev.event_type)}</span></td>
                <td><code>${escapeHtml(ev.target_type)}</code></td>
                <td class="mono">${copyChip(ev.target_id, ev.target_id)}</td>
                <td class="muted nowrap">${escapeHtml(fmtDate(ev.occurred_at))}</td>
              </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>`;
  return events;
}

/* ==================== EVENT WIRING ==================== */

function bindEvents() {
  setUnauthorizedHandler(() => {
    showLoginScreen("Session expired. Please sign in again.");
  });

  // Global 1-click copy & modal close delegation
  document.addEventListener("click", async (e) => {
    const copyBtn = e.target.closest("button[data-copy]");
    if (copyBtn) {
      const val = copyBtn.getAttribute("data-copy");
      try {
        await navigator.clipboard.writeText(val);
        showToast("Copied to clipboard", "success");
      } catch {
        showToast(val, "info");
      }
      return;
    }
    const closeBtn = e.target.closest("button[data-close-modal]");
    if (closeBtn) {
      closeModal(closeBtn.getAttribute("data-close-modal"));
    }
  });

  document.querySelectorAll(".modal").forEach((modal) => {
    modal.addEventListener("click", (e) => {
      if (e.target === modal) modal.classList.add("hidden");
    });
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document.querySelectorAll(".modal:not(.hidden)").forEach((m) => m.classList.add("hidden"));
    }
  });

  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errBox = document.getElementById("login-error");
    errBox.classList.add("hidden");
    const username = document.getElementById("login-username").value.trim();
    const password = document.getElementById("login-password").value;
    try {
      const res = await login(username, password);
      state.user = res.user;
      renderRoleShell();
      await refreshPendingReviewsBadge();
      await activateTab(defaultTabForRoles(state.user.roles));
    } catch (err) {
      errBox.textContent = err.message || "Authentication failed";
      errBox.classList.remove("hidden");
    }
  });

  document.getElementById("logout-btn").addEventListener("click", async () => {
    try {
      await logout();
    } catch {
      // Clear local session regardless
    }
    showLoginScreen();
  });

  document.querySelectorAll(".nav-item[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => activateTab(btn.getAttribute("data-tab")));
  });

  document.getElementById("refresh-active-btn").addEventListener("click", () => {
    if (state.activeTab) refreshTabData(state.activeTab);
  });

  /* Modal Openers */
  document.getElementById("open-register-plugin-btn").addEventListener("click", () => openModal("register-plugin-modal"));
  document.getElementById("open-create-policy-btn").addEventListener("click", () => openModal("create-policy-modal"));
  document.getElementById("open-create-user-btn").addEventListener("click", () => openModal("create-user-modal"));
  document.getElementById("open-create-dataset-btn").addEventListener("click", () => openModal("create-dataset-modal"));
  document.getElementById("open-upload-zip-btn").addEventListener("click", () => openModal("upload-zip-modal"));
  document.getElementById("open-create-workflow-btn").addEventListener("click", () => openModal("create-workflow-modal"));

  /* Search Filters */
  document.getElementById("plugins-search").addEventListener("input", renderPluginsTable);
  document.getElementById("policies-search").addEventListener("input", renderPoliciesTable);
  document.getElementById("users-search").addEventListener("input", renderUsersTable);
  document.getElementById("datasets-search").addEventListener("input", renderDatasetsList);

  /* Plugins */
  document.getElementById("available-plugin-select").addEventListener("change", renderAvailablePluginPreview);

  document.getElementById("register-available-plugin-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const idx = Number(document.getElementById("available-plugin-select").value);
    const selected = state.availablePlugins[idx];
    if (!selected) return;
    try {
      await registerPlugin({
        plugin_id: selected.plugin_id,
        version: selected.version,
        name: selected.name,
        domain_type: selected.domain_type,
        capabilities: selected.capabilities,
        artifact_ref: selected.artifact_ref,
        artifact_hash: selected.artifact_hash,
        registration_metadata: { discovered_via_ui: true },
      });
      closeModal("register-plugin-modal");
      showToast(`Registered ${selected.plugin_id}:${selected.version}`, "success");
      await loadPluginsTab();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("inspect-plugin-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const ref = document.getElementById("inspect-plugin-ref").value.trim();
    if (!ref) return;
    try {
      const inspected = await inspectPlugin(ref);
      await registerPlugin({
        plugin_id: inspected.plugin_id,
        version: inspected.version,
        name: inspected.name,
        domain_type: inspected.domain_type,
        capabilities: inspected.capabilities,
        artifact_ref: inspected.artifact_ref,
        artifact_hash: inspected.artifact_hash,
        registration_metadata: { inspected_via_ui: true },
      });
      closeModal("register-plugin-modal");
      showToast(`Inspected and registered ${inspected.plugin_id}:${inspected.version}`, "success");
      document.getElementById("inspect-plugin-ref").value = "";
      await loadPluginsTab();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("registered-plugins-list").addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-action]");
    if (!btn) return;
    const action = btn.getAttribute("data-action");
    const id = btn.getAttribute("data-id");
    try {
      if (action === "enable-plugin") {
        await enablePlugin(id);
        showToast("Plugin enabled", "success");
        await loadPluginsTab();
      } else if (action === "disable-plugin") {
        await disablePlugin(id);
        showToast("Plugin disabled", "success");
        await loadPluginsTab();
      } else if (action === "suggest-from-plugin") {
        await activateTab("policies");
        await loadPoliciesTab(id);
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  /* Policies */
  document.getElementById("add-condition-btn").addEventListener("click", () => addConditionRow());
  document.getElementById("suggest-policy-btn").addEventListener("click", async () => {
    const id = document.getElementById("suggest-policy-plugin-select").value;
    try {
      await applySuggestedPolicy(id);
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("create-policy-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const rows = Array.from(document.querySelectorAll("#policy-conditions-container .condition-row"));
    const conditions = rows.map((row) => ({
      metric: row.querySelector(".cond-metric").value.trim(),
      operator: row.querySelector(".cond-operator").value,
      threshold: Number(row.querySelector(".cond-threshold").value),
    }));
    const sourcePlugin = document.getElementById("policy-source-plugin").value || null;
    try {
      await createPolicy({
        policy_key: document.getElementById("policy-key").value.trim(),
        version: document.getElementById("policy-version").value.trim(),
        source_plugin_registration_id: sourcePlugin,
        conditions,
        combination_rule: document.getElementById("policy-combination-rule").value,
        metadata: {},
      });
      closeModal("create-policy-modal");
      showToast("Quality Gate Policy created", "success");
      await loadPoliciesTab();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("policies-list").addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-action='disable-policy']");
    if (!btn) return;
    try {
      await disablePolicy(btn.getAttribute("data-id"));
      showToast("Policy disabled", "success");
      await loadPoliciesTab();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  /* Users */
  document.getElementById("create-user-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const roles = Array.from(document.querySelectorAll('#new-user-roles input:checked')).map(
      (cb) => cb.value
    );
    try {
      await createUser({
        username: document.getElementById("new-user-username").value.trim(),
        display_name: document.getElementById("new-user-display").value.trim(),
        email: document.getElementById("new-user-email").value.trim(),
        password: document.getElementById("new-user-password").value,
        roles,
        is_active: true,
      });
      closeModal("create-user-modal");
      showToast("User created", "success");
      e.target.reset();
      await loadUsersTab();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("users-list").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-action='edit-user']");
    if (btn) openEditUserModal(btn.getAttribute("data-id"));
  });

  document.getElementById("close-edit-user-btn").addEventListener("click", () => closeModal("edit-user-modal"));
  document.getElementById("cancel-edit-user-btn").addEventListener("click", () => closeModal("edit-user-modal"));

  document.getElementById("edit-user-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const userId = document.getElementById("edit-user-id").value;
    const roles = Array.from(document.querySelectorAll('#edit-user-roles input:checked')).map(
      (cb) => cb.value
    );
    const payload = {
      display_name: document.getElementById("edit-user-display").value.trim(),
      roles,
      is_active: document.getElementById("edit-user-active").checked,
    };
    const pw = document.getElementById("edit-user-password").value;
    if (pw) payload.password = pw;
    try {
      await updateUser(userId, payload);
      closeModal("edit-user-modal");
      showToast("User updated", "success");
      await loadUsersTab();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  /* Datasets & ZIP upload */
  document.getElementById("create-dataset-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await createDataset({
        name: document.getElementById("dataset-name").value.trim(),
        description: document.getElementById("dataset-description").value.trim(),
        metadata: {},
      });
      closeModal("create-dataset-modal");
      showToast("Dataset created", "success");
      e.target.reset();
      await loadDatasetsTab();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("datasets-list").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-action='upload-to-dataset']");
    if (!btn) return;
    document.getElementById("upload-dataset-select").value = btn.getAttribute("data-id");
    openModal("upload-zip-modal");
  });

  const dropzone = document.getElementById("zip-dropzone");
  const fileInput = document.getElementById("upload-zip-file");
  const setSelectedFile = (file) => {
    state.selectedZipFile = file || null;
    const label = document.getElementById("zip-dropzone-label");
    label.textContent = file
      ? `Selected archive: ${file.name} (${Math.round(file.size / 1024)} KB)`
      : "Drop a .zip archive here or click to browse";
  };

  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });
  fileInput.addEventListener("change", () => setSelectedFile(fileInput.files[0]));
  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer && e.dataTransfer.files[0]) {
      setSelectedFile(e.dataTransfer.files[0]);
    }
  });

  document.getElementById("upload-dataset-zip-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const datasetId = document.getElementById("upload-dataset-select").value;
    if (!datasetId || !state.selectedZipFile) {
      showToast("Select a dataset and a .zip archive first", "error");
      return;
    }
    const split = document.getElementById("upload-split").value;
    const note = document.getElementById("upload-note").value;
    try {
      const version = await uploadDatasetZip(datasetId, state.selectedZipFile, split, note);
      closeModal("upload-zip-modal");
      showToast(`Uploaded v${version.version} (SHA-256: ${version.content_identity.slice(0, 12)})`, "success");
      setSelectedFile(null);
      fileInput.value = "";
      await loadDatasetsTab();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  /* Workflows */
  document.getElementById("workflow-state-filter").addEventListener("change", () => loadWorkflowsTab());

  document.getElementById("create-workflow-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const trainingCfg = JSON.parse(document.getElementById("wf-training-config").value || "{}");
      const evalCfg = JSON.parse(document.getElementById("wf-evaluation-config").value || "{}");
      const prepEnabled = document.getElementById("wf-preprocessing-enabled").checked;
      const wf = await createWorkflow({
        source_dataset_version_id: document.getElementById("wf-source-version").value,
        evaluation_dataset_version_id: document.getElementById("wf-eval-version").value,
        plugin_registration_id: document.getElementById("wf-plugin").value,
        quality_gate_policy_id: document.getElementById("wf-policy").value,
        lifecycle_config: {
          validation_config: {},
          training_config: trainingCfg,
          evaluation_config: evalCfg,
          preprocessing_enabled: prepEnabled,
        },
        metadata: {},
      });
      closeModal("create-workflow-modal");
      state.selectedWorkflowId = wf.id;
      showToast("Workflow created", "success");
      await loadWorkflowsTab();
    } catch (err) {
      showToast(err.message || "Invalid workflow input", "error");
    }
  });

  document.getElementById("workflows-list").addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-action]");
    if (!btn) return;
    const action = btn.getAttribute("data-action");
    const id = btn.getAttribute("data-id");
    try {
      if (action === "inspect-workflow") {
        await inspectWorkflow(id);
      } else if (action === "view-provenance") {
        await activateTab("provenance");
        setProvenanceRootType("workflow");
        document.getElementById("provenance-workflow-id").value = id;
        await inspectProvenanceWorkflow(id, "workflow");
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("run-async-btn").addEventListener("click", async () => {
    if (!state.selectedWorkflowId) return;
    try {
      await runWorkflowAsync(state.selectedWorkflowId);
      showToast("Workflow queued for background execution", "success");
      await inspectWorkflow(state.selectedWorkflowId);
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  /* Reviews */
  document.getElementById("review-tasks-list").addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-action='open-review']");
    if (!btn) return;
    try {
      await openReviewDetail(btn.getAttribute("data-id"));
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  for (const [btnId, decision] of [
    ["approve-review-btn", "APPROVE"],
    ["reject-review-btn", "REJECT"],
  ]) {
    document.getElementById(btnId).addEventListener("click", async () => {
      if (!state.selectedReviewTaskId) return;
      const comment = document.getElementById("review-comment").value.trim() || null;
      try {
        await submitReviewDecision(state.selectedReviewTaskId, { decision, comment });
        showToast(`Submitted ${decision}`, "success");
        state.selectedReviewTaskId = null;
        document.getElementById("review-comment").value = "";
        await loadReviewsTab();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  /* Provenance */
  document.getElementById("provenance-root-tabs").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-root]");
    if (!btn) return;
    setProvenanceRootType(btn.getAttribute("data-root"));
  });

  document.getElementById("provenance-dag-cards").addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-trace-type]");
    if (!btn) return;
    const rType = btn.getAttribute("data-trace-type");
    const rId = btn.getAttribute("data-trace-id");
    setProvenanceRootType(rType);
    document.getElementById("provenance-workflow-id").value = rId;
    try {
      await inspectProvenanceWorkflow(rId, rType);
      document.getElementById("tab-provenance").scrollIntoView({ behavior: "smooth", block: "start" });
      showToast(`Loaded lineage from ${rType.replace("_", " ")} root`, "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("provenance-workflow-select").addEventListener("change", async (e) => {
    const id = e.target.value;
    if (!id) return;
    document.getElementById("provenance-workflow-id").value = id;
    try {
      await inspectProvenanceWorkflow(id, state.provenanceRootType);
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("provenance-lookup-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("provenance-workflow-id").value.trim();
    if (!id) return;
    try {
      await inspectProvenanceWorkflow(id, state.provenanceRootType);
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  const runAuditFilter = async () => {
    try {
      await loadAuditEventsPanel();
    } catch (err) {
      showToast(err.message, "error");
    }
  };
  document.getElementById("load-audit-btn").addEventListener("click", runAuditFilter);
  document.getElementById("audit-event-type").addEventListener("change", runAuditFilter);
}

async function bootstrap() {
  initTheme();
  bindEvents();
  try {
    const me = await getMe();
    state.user = me;
    renderRoleShell();
    await refreshPendingReviewsBadge();
    await activateTab(defaultTabForRoles(me.roles));
  } catch {
    showLoginScreen();
  }
}

bootstrap();
