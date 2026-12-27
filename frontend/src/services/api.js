const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path, options) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

export function getProjects() {
  return request("/api/projects");
}

export function createProject(name) {
  return request("/api/projects", {
    method: "POST",
    body: JSON.stringify({ name }),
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
