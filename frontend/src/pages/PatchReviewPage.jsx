import React, { useEffect, useState } from "react";
import { applyPatchProposal, getAnalyses, getFindings, getPatchProposals } from "../services/api";

export function PatchReviewPage() {
  const [proposals, setProposals] = useState([]);
  const [findingId, setFindingId] = useState(null);
  const [applying, setApplying] = useState(false);
  const [applyResult, setApplyResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError("");
      try {
        const analyses = await getAnalyses();
        if (!analyses?.length) {
          setProposals([]);
          return;
        }
        const findings = await getFindings(analyses[0].id);
        if (!findings?.length) {
          setProposals([]);
          return;
        }
        const actionable = findings.find((finding) => finding.assessment_status === "actionable");
        if (!actionable) {
          setProposals([]);
          return;
        }
        setFindingId(actionable.id);
        const data = await getPatchProposals(actionable.id);
        setProposals(data || []);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  async function handleApply(proposal) {
    if (!findingId) return;
    setApplying(true);
    setApplyResult(null);
    setError("");
    try {
      const result = await applyPatchProposal(findingId, proposal, false);
      setApplyResult(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setApplying(false);
    }
  }

  if (loading) return <p className="loading-state">Loading patch proposals...</p>;
  if (error) return <div className="alert alert--error" role="alert"><strong>Could not load proposals</strong><p>{error}</p></div>;

  return (
    <section className="content-panel">
      <div className="panel-heading"><h2>Patch proposals</h2><span className="count-label">{proposals.length} proposals</span></div>
      {applyResult && (
        <div className={applyResult.verification_status === "passed" ? "alert alert--success" : "alert alert--warning"} role="status">
          <strong>{applyResult.verification_status}</strong>
          <p>{applyResult.message}</p>
          {applyResult.retry_eligible && <p>A feedback-guided retry is eligible.</p>}
        </div>
      )}
      {proposals.length === 0 ? (
        <p>No patch proposals are available yet.</p>
      ) : (
        <div className="table-scroll">
          <table>
            <thead><tr><th>Rationale</th><th>Confidence</th><th>Diff</th><th>Review</th></tr></thead>
            <tbody>
              {proposals.map((proposal) => (
                <tr key={proposal.proposal_id}>
                  <td>{proposal.rationale || "—"}</td>
                  <td>{proposal.confidence?.toFixed(2) || "—"}</td>
                  <td>
                    <pre className="patch-diff">{proposal.patch_diff}</pre>
                  </td>
                  <td>
                    <button
                      className="button button--small"
                      disabled={applying}
                      onClick={() => handleApply(proposal)}
                      type="button"
                    >
                      {applying ? "Applying..." : "Apply to disposable copy"}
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
