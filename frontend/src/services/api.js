const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = body?.detail;
    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg).join("; ")
      : typeof detail === "string"
        ? detail
        : `Request failed (${response.status})`;
    throw new Error(message);
  }
  return response.json();
}

export function getProjects() {
  return request("/api/projects");
}

export function createProject(name, description = "") {
  return request("/api/projects", {
    method: "POST",
    body: JSON.stringify({ name, description }),
  });
}

export function uploadProjectArchive({ description, file, name }) {
  const body = new FormData();
  body.set("name", name);
  body.set("description", description);
  body.set("file", file);

  return request("/api/projects/upload", {
    method: "POST",
    body,
  });
}

export function getHealth() {
  return request("/api/health");
}

export function getAnalyses() {
  return request("/api/analyses");
}

export function createAnalysis(projectId) {
  return request("/api/analyses", {
    method: "POST",
    body: JSON.stringify({ project_id: projectId }),
  });
}

export function getFindings(analysisId) {
  return request(`/api/findings?analysis_id=${encodeURIComponent(analysisId)}`);
}
