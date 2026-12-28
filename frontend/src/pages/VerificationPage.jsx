import React, { useEffect, useState } from "react";
import { getAnalyses, getVerificationResults } from "../services/api";

export function VerificationPage() {
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError("");
      try {
        const analyses = await getAnalyses();
        if (!analyses?.length) {
          setResults([]);
          return;
        }
        const data = await getVerificationResults(analyses[0].id);
        setResults(data || []);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  if (loading) return <p className="loading-state">Loading verification results...</p>;
  if (error) return <div className="alert alert--error" role="alert"><strong>Could not load verification results</strong><p>{error}</p></div>;

  return (
    <section className="content-panel">
      <div className="panel-heading"><h2>Verification results</h2><span className="count-label">{results.length} results</span></div>
      {results.length === 0 ? (
        <p>No verification results are available yet.</p>
      ) : (
        <div className="table-scroll">
          <table>
            <thead><tr><th>Finding</th><th>Status</th><th>Classification</th><th>Evidence</th></tr></thead>
            <tbody>
              {results.map((result, index) => (
                <tr key={result.id || index}>
                  <td>{result.finding_id ?? "—"}</td>
                  <td>{result.status || "—"}</td>
                  <td>{result.classification || "—"}</td>
                  <td>{result.rationale || result.evidence?.join("; ") || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
