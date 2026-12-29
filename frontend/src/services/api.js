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

export function getAnalysis(analysisId) {
  return request(`/api/analyses/${analysisId}`);
}

export function assessFinding(findingId) {
  return request(`/api/findings/${findingId}/assess`, {
    method: "POST",
  });
}

export function getAnalysisReport(analysisId) {
  return request(`/api/analyses/${analysisId}/report`);
}

export function runAnalysis(analysisId) {
  return request(`/api/analyses/${analysisId}/run`, {
    method: "POST",
  });
}

// Patch proposal and review APIs
export function getPatchProposals(findingId) {
  return request(`/api/findings/${findingId}/proposals`, {
    method: "POST",
  });
}

// Verification APIs
export function getVerificationResults(analysisId) {
  return request(`/api/analyses/${analysisId}/verification`);
}

// Feedback and retry APIs
export function recordFeedback(feedbackData) {
  return request(`/api/findings/${feedbackData.finding_id}/feedback`, {
    method: "POST",
    body: JSON.stringify({
      decision: feedbackData.decision,
      confidence: feedbackData.confidence,
      rationale: feedbackData.rationale,
      evidence: feedbackData.evidence,
    }),
  });
}

export function applyPatchProposal(findingId, proposal, retry = false) {
  return request(`/api/findings/${findingId}/apply`, {
    method: "POST",
    body: JSON.stringify({
      patch_diff: proposal.patch_diff,
      rationale: proposal.rationale,
      confidence: proposal.confidence,
      proposal_model: proposal.proposal_model,
      proposal_id: proposal.proposal_id,
      reviewed: true,
      retry,
    }),
  });
}