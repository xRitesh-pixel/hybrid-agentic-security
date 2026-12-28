import React, { useEffect, useState } from "react";
import { createAnalysis, getAnalyses, getProjects, runAnalysis } from "../services/api";

export function AnalysesPage({ onNavigate }) {
  const [analyses, setAnalyses] = useState([]);
  const [projects, setProjects] = useState([]);
  const [projectId, setProjectId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const [analysisData, projectData] = await Promise.all([
        getAnalyses(),
        getProjects(),
      ]);
      setAnalyses(analysisData || []);
      setProjects(projectData || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleCreate(event) {
    event.preventDefault();
    if (!projectId) return;
    setLoading(true);
    setError("");
    try {
      await createAnalysis(projectId);
      await load();
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  }

  async function handleRun(analysisId) {
    setLoading(true);
    setError("");
    try {
      await runAnalysis(analysisId);
      await load();
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  }

  return (
    <>
      <section className="content-panel">
        <div className="panel-heading"><h2>Create analysis</h2></div>
        <form className="project-form" onSubmit={handleCreate}>
          <label htmlFor="analysis-project">Prepared project</label>
          <select
            id="analysis-project"
            onChange={(event) => setProjectId(event.target.value)}
            value={projectId}
            required
          >
            <option value="">Select a project</option>
            {projects.map((project) => (
              <option key={project.id} value={project.id}>{project.name}</option>
            ))}
          </select>
          <button className="button button--primary" disabled={!projectId} type="submit">
            Create analysis
          </button>
        </form>
      </section>

      {error && (
        <div className="alert alert--error" role="alert">
          <strong>Analysis request failed</strong>
          <p>{error}</p>
        </div>
      )}

      <section className="content-panel">
        <div className="panel-heading"><h2>Existing analyses</h2></div>
        {loading ? (
          <p className="loading-state">Loading analyses...</p>
        ) : analyses.length === 0 ? (
          <p className="empty-state"><strong>No analyses yet</strong></p>
        ) : (
          <div className="table-scroll">
            <table>
              <thead><tr><th>Project</th><th>Status</th><th>Created</th><th>Actions</th></tr></thead>
              <tbody>
                {analyses.map((analysis) => (
                  <tr key={analysis.id}>
                    <td>{analysis.project_name || analysis.project_id || "—"}</td>
                    <td>{analysis.status}</td>
                    <td>{analysis.created_at || "—"}</td>
                    <td>
                      {analysis.status === "queued" ? (
                        <button
                          className="button button--small"
                          onClick={() => handleRun(analysis.id)}
                          type="button"
                        >
                          Run
                        </button>
                      ) : (
                        <button
                          className="button button--small"
                          onClick={() => onNavigate("findings")}
                          type="button"
                        >
                          View findings
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
