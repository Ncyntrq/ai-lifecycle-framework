const API_PREFIX = "/api";

export class ApiError extends Error {
  constructor(status, message, errorCode = "ApiError", detail = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = errorCode;
    this.detail = detail;
  }
}

let unauthorizedHandler = null;

export function setUnauthorizedHandler(fn) {
  unauthorizedHandler = fn;
}

function buildErrorMessage(payload, fallbackStatus) {
  if (!payload || typeof payload !== "object") {
    return `HTTP ${fallbackStatus}`;
  }
  if (typeof payload.detail === "string" && payload.detail.trim()) {
    return payload.detail;
  }
  if (Array.isArray(payload.detail)) {
    return payload.detail
      .map((item) => {
        if (typeof item === "string") return item;
        if (item && typeof item === "object") {
          const loc = Array.isArray(item.loc) ? item.loc.join(".") : "";
          return loc ? `${loc}: ${item.msg || "invalid"}` : item.msg || JSON.stringify(item);
        }
        return String(item);
      })
      .join("; ");
  }
  return `HTTP ${fallbackStatus}`;
}

export async function apiFetch(path, options = {}) {
  const {
    method = "GET",
    body = undefined,
    headers = {},
    rawBody = false,
    skipUnauthorizedRedirect = false,
  } = options;

  const finalHeaders = { ...headers };
  let finalBody = body;
  if (body !== undefined && !rawBody) {
    finalHeaders["Content-Type"] = "application/json";
    finalBody = JSON.stringify(body);
  }

  const response = await fetch(`${API_PREFIX}${path}`, {
    method,
    headers: finalHeaders,
    body: finalBody,
    credentials: "same-origin",
  });

  if (response.status === 204) {
    return null;
  }

  const contentType = response.headers.get("content-type") || "";
  let parsed = null;
  if (contentType.includes("application/json")) {
    parsed = await response.json();
  } else {
    const text = await response.text();
    parsed = text ? { detail: text } : null;
  }

  if (!response.ok) {
    if (response.status === 401 && !skipUnauthorizedRedirect && unauthorizedHandler) {
      unauthorizedHandler();
    }
    const msg = buildErrorMessage(parsed, response.status);
    const code = parsed && parsed.error_code ? parsed.error_code : "HttpError";
    throw new ApiError(response.status, msg, code, parsed ? parsed.detail : null);
  }

  return parsed;
}

export function getReadiness() {
  return apiFetch("/ready", { skipUnauthorizedRedirect: true });
}

export function login(username, password) {
  return apiFetch("/auth/login", {
    method: "POST",
    body: { username, password },
    skipUnauthorizedRedirect: true,
  });
}

export function logout() {
  return apiFetch("/auth/logout", {
    method: "POST",
    skipUnauthorizedRedirect: true,
  });
}

export function getMe() {
  return apiFetch("/auth/me", { skipUnauthorizedRedirect: true });
}

export function listUsers() {
  return apiFetch("/users");
}

export function createUser(payload) {
  return apiFetch("/users", { method: "POST", body: payload });
}

export function updateUser(userId, payload) {
  return apiFetch(`/users/${encodeURIComponent(userId)}`, { method: "PATCH", body: payload });
}

export function listAvailablePlugins(includeDemo = true) {
  const flag = includeDemo ? "true" : "false";
  return apiFetch(`/plugins/available?include_demo=${flag}`);
}

export function inspectPlugin(artifactRef) {
  return apiFetch("/plugins/inspect", {
    method: "POST",
    body: { artifact_ref: artifactRef },
  });
}

export function listPlugins() {
  return apiFetch("/plugins?limit=500");
}

export function registerPlugin(payload) {
  return apiFetch("/plugins", { method: "POST", body: payload });
}

export function enablePlugin(pluginRegistrationId) {
  return apiFetch(`/plugins/${encodeURIComponent(pluginRegistrationId)}/enable`, {
    method: "POST",
  });
}

export function disablePlugin(pluginRegistrationId) {
  return apiFetch(`/plugins/${encodeURIComponent(pluginRegistrationId)}/disable`, {
    method: "POST",
  });
}

export function getRecommendedPolicy(pluginRegistrationId) {
  return apiFetch(`/plugins/${encodeURIComponent(pluginRegistrationId)}/recommended-policy`);
}

export function listPolicies() {
  return apiFetch("/quality-gate-policies?limit=500");
}

export function createPolicy(payload) {
  return apiFetch("/quality-gate-policies", { method: "POST", body: payload });
}

export function disablePolicy(policyId) {
  return apiFetch(`/quality-gate-policies/${encodeURIComponent(policyId)}/disable`, {
    method: "POST",
  });
}

export function listDatasets() {
  return apiFetch("/datasets?limit=500");
}

export function createDataset(payload) {
  return apiFetch("/datasets", { method: "POST", body: payload });
}

export function listDatasetVersions(datasetId) {
  return apiFetch(`/datasets/${encodeURIComponent(datasetId)}/versions?limit=500`);
}

export function uploadDatasetZip(datasetId, file, split = "", note = "") {
  const params = new URLSearchParams();
  if (split && split.trim()) params.set("split", split.trim());
  if (note && note.trim()) params.set("note", note.trim());
  const qs = params.toString();
  const suffix = qs ? `?${qs}` : "";
  return apiFetch(`/datasets/${encodeURIComponent(datasetId)}/versions/upload${suffix}`, {
    method: "POST",
    rawBody: true,
    headers: { "Content-Type": "application/zip" },
    body: file,
  });
}

export function listWorkflows(stateFilter = "") {
  const suffix = stateFilter ? `?state=${encodeURIComponent(stateFilter)}&limit=500` : "?limit=500";
  return apiFetch(`/workflows${suffix}`);
}

export function createWorkflow(payload) {
  return apiFetch("/workflows", { method: "POST", body: payload });
}

export function getWorkflow(workflowId) {
  return apiFetch(`/workflows/${encodeURIComponent(workflowId)}`);
}

export function runWorkflowAsync(workflowId) {
  return apiFetch(`/workflows/${encodeURIComponent(workflowId)}/run-async`, {
    method: "POST",
  });
}

export function getWorkflowJob(workflowId) {
  return apiFetch(`/workflows/${encodeURIComponent(workflowId)}/job`);
}

export function getWorkflowStage(workflowId) {
  return apiFetch(`/workflows/${encodeURIComponent(workflowId)}/stage`);
}

export function listReviewTasks() {
  return apiFetch("/review-tasks?limit=500");
}

export function getReviewTaskDetail(reviewTaskId) {
  return apiFetch(`/review-tasks/${encodeURIComponent(reviewTaskId)}/detail`);
}

export function submitReviewDecision(reviewTaskId, payload) {
  return apiFetch(`/review-tasks/${encodeURIComponent(reviewTaskId)}/decisions`, {
    method: "POST",
    body: payload,
  });
}

export function getWorkflowProvenance(workflowId) {
  return apiFetch(`/provenance/workflows/${encodeURIComponent(workflowId)}`);
}

export function getModelProvenance(modelVersionId) {
  return apiFetch(`/provenance/models/${encodeURIComponent(modelVersionId)}`);
}

export function getReviewDecisionProvenance(reviewDecisionId) {
  return apiFetch(`/provenance/review-decisions/${encodeURIComponent(reviewDecisionId)}`);
}

export function listAuditEvents(targetType = "", eventType = "", actorId = "") {
  const params = new URLSearchParams({ limit: "100" });
  if (targetType && targetType.trim()) params.set("target_type", targetType.trim());
  if (eventType && eventType.trim()) params.set("event_type", eventType.trim());
  if (actorId && actorId.trim()) params.set("actor_id", actorId.trim());
  return apiFetch(`/provenance/audit-events?${params.toString()}`);
}
