import React, { useEffect, useState } from "react";
import { assessFinding, getAnalyses, getFindings } from "../services/api";

export function FindingsPage() {
  const [findings, setFindings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [analyses, setAnalyses] = useState([]);
  const [analysisId, setAnalysisId] = useState("");
  const [assessingId, setAssessingId] = useState(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError("");
      try {
        const analysisData = await getAnalyses();
        setAnalyses(analysisData || []);
        if (!analysisData?.length) {
          setFindings([]);
          return;
        }
        const selectedId = analysisId || String(analysisData[0].id);
        setAnalysisId(selectedId);
        const data = await getFindings(selectedId);
        setFindings(data || []);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  async function handleAnalysisChange(event) {
    const selectedId = event.target.value;
    setAnalysisId(selectedId);
    setLoading(true);
    setError("");
    try {
      setFindings(await getFindings(selectedId));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleAssess(findingId) {
    setAssessingId(findingId);
    setError("");
    try {
      const updated = await assessFinding(findingId);
      setFindings((current) =>
        current.map((finding) => finding.id === updated.id ? updated : finding)
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setAssessingId(null);
    }
  }

  if (loading) return <p className="loading-state">Loading findings...</p>;
  if (error) return <div className="alert alert--error" role="alert"><strong>Could not load findings</strong><p>{error}</p></div>;

  return (
    <section className="content-panel">
      <div className="panel-heading"><h2>Findings</h2><span className="count-label">{findings.length} findings</span></div>
      {analyses.length > 0 && (
        <label htmlFor="findings-analysis">Analysis</label>
      )}
      {analyses.length > 0 && (
        <select id="findings-analysis" onChange={handleAnalysisChange} value={analysisId}>
          {analyses.map((analysis) => (
            <option key={analysis.id} value={analysis.id}>
              Analysis {analysis.id} - {analysis.status}
            </option>
          ))}
        </select>
      )}
      {findings.length === 0 ? (
        <p>No findings are available yet. Run an analysis from the Analyses page.</p>
      ) : (
        <div className="table-scroll">
          <table>
            <thead><tr><th>Title</th><th>File</th><th>Line</th><th>Severity</th><th>Assessment</th><th>Action</th></tr></thead>
            <tbody>
              {findings.map((finding) => (
                <tr key={finding.id}>
                  <td><strong>{finding.title}</strong></td>
                  <td>{finding.file_path || "—"}</td>
                  <td>{finding.line_number ?? "—"}</td>
                  <td>{finding.severity || "—"}</td>
                  <td>{finding.assessment_status || "Not assessed"}</td>
                  <td>
                    <button
                      className="button button--small"
                      disabled={assessingId === finding.id}
                      onClick={() => handleAssess(finding.id)}
                      type="button"
                    >
                      {assessingId === finding.id ? "Assessing..." : finding.assessment_status ? "Re-assess" : "Assess"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
