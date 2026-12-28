import React, { useCallback, useEffect, useState } from "react";
import { getAnalysisReport, getAnalyses, getProjects, uploadProjectArchive } from "./services/api";
import { AnalysesPage } from "./pages/AnalysesPage";
import { FindingsPage } from "./pages/FindingsPage";
import { PatchReviewPage } from "./pages/PatchReviewPage";
import { VerificationPage } from "./pages/VerificationPage";

const primaryNavigation = [
  { id: "dashboard", label: "Dashboard", icon: "dashboard" },
  { id: "projects", label: "Projects", icon: "folder" },
  { id: "analyses", label: "Analyses", icon: "analysis" },
  { id: "findings", label: "Findings", icon: "findings" },
];

const workflowNavigation = [
  { id: "patch", label: "Patch review", icon: "patch" },
  { id: "verification", label: "Verification", icon: "verification" },
];

const pageDetails = {
  dashboard: {
    title: "Dashboard",
    description: "Project intake status from the connected workspace.",
  },
  projects: {
    title: "Projects",
    description: "Upload ZIP archives to validate and prepare isolated project workspaces.",
  },
  analyses: {
    title: "Analyses",
    description: "Analysis records and scanner results.",
  },
  findings: {
    title: "Findings",
    description: "Scanner findings from completed analyses.",
  },
  patch: {
    title: "Patch review",
    description: "Generated patches awaiting human review.",
  },
  verification: {
    title: "Verification",
    description: "Container verification results.",
  },
  reports: {
    title: "Reports",
    description: "Evaluation results and experiment metrics.",
  },
};

function Icon({ name }) {
  const paths = {
    dashboard: "M3 3h7v7H3zM14 3h7v7h-7zM14 14h7v7h-7zM3 14h7v7h-7z",
    folder: "M3 6h7l2 2h9v11H3zM3 9h18",
    analysis: "M3 12h4l3-7 4 14 3-7h4",
    findings: "M12 3 4 6v5c0 5 3.5 8 8 10 4.5-2 8-5 8-10V6zM9 12l2 2 4-4",
    patch: "m14 7 3-3 3 3-3 3M4 20l5-.8L19 9l-4-4L5 15z",
    verification: "m5 12 4 4L19 6M12 3a9 9 0 1 0 9 9",
    reports: "M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h7",
  };

  return (
    <svg aria-hidden="true" className="icon" fill="none" viewBox="0 0 24 24">
      <path
        d={paths[name] || paths.findings}
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.7"
      />
    </svg>
  );
}

function EmptyState({ action, children, title }) {
  return (
    <div className="empty-state">
      <div aria-hidden="true" className="empty-state-mark">—</div>
      <h3>{title}</h3>
      <p>{children}</p>
      {action}
    </div>
  );
}

function NavButton({ activePage, item, onNavigate }) {
  return (
    <button
      aria-current={activePage === item.id ? "page" : undefined}
      className={`nav-item${activePage === item.id ? " nav-item--active" : ""}`}
      onClick={() => onNavigate(item.id)}
      type="button"
    >
      <Icon name={item.icon} />
      <span>{item.label}</span>
    </button>
  );
}

function formatTime(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "—"
    : date.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
}

function DashboardPage({ onNavigate, onRetry, loadState, loadError, projects }) {
  if (loadState === "loading") {
    return <p className="loading-state">Loading projects...</p>;
  }

  if (loadState === "error") {
    return (
      <section className="content-panel">
        <div className="alert alert--error" role="alert">
          <strong>Could not load project data</strong>
          <p>{loadError}</p>
        </div>
        <button className="button button--secondary" onClick={onRetry} type="button">
          Retry
        </button>
      </section>
    );
  }

  return (
    <>
      <section aria-label="Workspace summary" className="summary-grid">
        <article className="summary-card">
          <div className="summary-card-heading">
            <span className="summary-icon"><Icon name="folder" /></span>
            <span>Projects</span>
          </div>
          <strong className="summary-value">{projects.length}</strong>
        </article>
        <article className="summary-card">
          <div className="summary-card-heading">
            <span className="summary-icon"><Icon name="verification" /></span>
            <span>Prepared workspaces</span>
          </div>
          <strong className="summary-value">
            {projects.filter((project) => project.workspace_ready).length}
          </strong>
        </article>
      </section>

      <section className="content-panel">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Workspace</p>
            <h2>Recent projects</h2>
          </div>
        </div>
        {projects.length === 0 ? (
          <EmptyState
            action={
              <button className="button button--primary" onClick={() => onNavigate("projects")} type="button">
                Upload a project
              </button>
            }
            title="No projects yet"
          >
            Upload a ZIP archive to create a prepared project workspace.
          </EmptyState>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Project</th>
                  <th>Archive</th>
                  <th>Created</th>
                  <th>Workspace</th>
                </tr>
              </thead>
              <tbody>
                {projects.slice(0, 5).map((project) => (
                  <tr key={project.id}>
                    <td><strong>{project.name}</strong></td>
                    <td>{project.archive_name || "Not uploaded"}</td>
                    <td>{formatTime(project.created_at)}</td>
                    <td>{project.workspace_ready ? "Prepared" : "Not prepared"}</td>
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

function ProjectsPage({
  description,
  fileInputKey,
  isLoading,
  isUploading,
  loadError,
  name,
  onFileChange,
  onDescriptionChange,
  onNameChange,
  onRetry,
  onSubmit,
  projects,
  selectedFile,
  uploadError,
}) {
  return (
    <>
      <div className="page-columns">
        <section className="content-panel">
          <div className="panel-heading"><h2>Upload a ZIP archive</h2></div>
          <p className="panel-description">
            The archive is validated and extracted into a separate project workspace.
          </p>
          <form className="project-form" onSubmit={onSubmit}>
            <label htmlFor="project-name">Project name</label>
            <input
              id="project-name"
              maxLength={200}
              onChange={(event) => onNameChange(event.target.value)}
              placeholder="Project name"
              required
              value={name}
            />
            <label htmlFor="project-description">Description</label>
            <textarea
              id="project-description"
              maxLength={2000}
              onChange={(event) => onDescriptionChange(event.target.value)}
              placeholder="Optional notes"
              rows={3}
              value={description}
            />
            <label htmlFor="project-archive">Project archive</label>
            <input
              accept=".zip,application/zip"
              id="project-archive"
              key={fileInputKey}
              onChange={(event) => onFileChange(event.target.files?.[0] || null)}
              required
              type="file"
            />
            {selectedFile && (
              <p className="field-hint">
                {selectedFile.name} · {(selectedFile.size / (1024 * 1024)).toFixed(1)} MiB
              </p>
            )}
            {uploadError && (
              <div className="alert alert--error" role="alert">
                <strong>Upload failed</strong>
                <p>{uploadError}</p>
              </div>
            )}
            <button
              className="button button--primary"
              disabled={!name.trim() || !selectedFile || isUploading}
              type="submit"
            >
              {isUploading ? "Uploading and preparing..." : "Upload and prepare"}
            </button>
          </form>
        </section>

        <section className="content-panel">
          <div className="panel-heading"><h2>Archive safety checks</h2></div>
          <ul className="preparation-list">
            <li>ZIP format and compressed size checked</li>
            <li>Entry count and expanded size bounded</li>
            <li>Unsafe paths and symlinks rejected</li>
            <li>Files extracted into a separate workspace</li>
          </ul>
        </section>
      </div>

      <section className="content-panel">
        <div className="panel-heading">
          <h2>Projects</h2>
          <span className="count-label">{projects.length} projects</span>
        </div>
        {loadError && (
          <div className="alert alert--error" role="alert">
            <strong>Could not load project records</strong>
            <p>{loadError}</p>
            <button className="button button--secondary" onClick={onRetry} type="button">Retry</button>
          </div>
        )}
        {isLoading ? (
          <p className="loading-state">Loading projects...</p>
        ) : projects.length === 0 && !loadError ? (
          <EmptyState title="No projects yet">Uploaded project archives will be listed here.</EmptyState>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr><th>Project</th><th>Archive</th><th>Created</th><th>Workspace</th></tr>
              </thead>
              <tbody>
                {projects.map((project) => (
                  <tr key={project.id}>
                    <td><strong>{project.name}</strong></td>
                    <td>{project.archive_name || "Not uploaded"}</td>
                    <td>{formatTime(project.created_at)}</td>
                    <td>{project.workspace_ready ? "Prepared" : "Not prepared"}</td>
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

function ReportsPage() {
  const [analyses, setAnalyses] = React.useState([]);
  const [analysisId, setAnalysisId] = React.useState("");
  const [report, setReport] = React.useState(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState("");

  React.useEffect(() => {
    async function load() {
      setLoading(true);
      setError("");
      try {
        const data = await getAnalyses();
        setAnalyses(data || []);
        if (data?.length) {
          setAnalysisId(String(data[0].id));
          setReport(await getAnalysisReport(data[0].id));
        }
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  async function loadReport(event) {
    const selectedId = event.target.value;
    setAnalysisId(selectedId);
    setError("");
    try {
      setReport(await getAnalysisReport(selectedId));
    } catch (err) {
      setError(err.message);
    }
  }

  function downloadReport() {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `analysis-${report.analysis.id}-report.json`;
    link.click();
    URL.revokeObjectURL(url);
  }

  if (loading) return <p className="loading-state">Loading report data...</p>;
  if (analyses.length === 0) {
    return (
      <section className="content-panel">
        <EmptyState title="No evaluation results">No completed analysis reports are available yet.</EmptyState>
      </section>
    );
  }

  return (
    <section className="content-panel">
      <div className="panel-heading">
        <div>
          <h2>Analysis report</h2>
        </div>
        <button className="button button--secondary" disabled={!report} onClick={downloadReport} type="button">Export JSON</button>
      </div>
      {error && <div className="alert alert--error" role="alert"><strong>Could not load report</strong><p>{error}</p></div>}
      <label htmlFor="report-analysis">Analysis</label>
      <select id="report-analysis" onChange={loadReport} value={analysisId}>
        {analyses.map((analysis) => (
          <option key={analysis.id} value={analysis.id}>Analysis {analysis.id} - {analysis.status}</option>
        ))}
      </select>
      {report && (
        <div className="summary-grid">
          {Object.entries(report.summary).map(([key, value]) => (
            <article className="summary-card" key={key}>
              <div className="summary-card-heading"><span>{key.replaceAll("_", " ")}</span></div>
              <strong className="summary-value">{value}</strong>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

export default function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const [projects, setProjects] = useState([]);
  const [projectLoadState, setProjectLoadState] = useState("loading");
  const [projectLoadError, setProjectLoadError] = useState("");
  const [projectName, setProjectName] = useState("");
  const [projectDescription, setProjectDescription] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [fileInputKey, setFileInputKey] = useState(0);
  const [uploadError, setUploadError] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [notice, setNotice] = useState("");
  const page = pageDetails[activePage] || pageDetails.dashboard;

  const loadProjects = useCallback(async () => {
    setProjectLoadState("loading");
    setProjectLoadError("");
    try {
      const result = await getProjects();
      if (!Array.isArray(result)) {
        throw new Error("The project API returned an invalid response.");
      }
      setProjects(result);
      setProjectLoadState("ready");
    } catch (error) {
      setProjectLoadError(error instanceof Error ? error.message : "Could not load projects.");
      setProjectLoadState("error");
    }
  }, []);

  useEffect(() => {
    loadProjects();
  }, [loadProjects]);

  function navigate(nextPage) {
    setActivePage(nextPage);
    setNotice("");
    setUploadError("");
  }

  async function handleUploadProject(event) {
    event.preventDefault();
    const name = projectName.trim();
    if (!name) return;
    if (!selectedFile) {
      setUploadError("Choose a ZIP archive to upload.");
      return;
    }

    setIsUploading(true);
    setUploadError("");
    setNotice("");
    try {
      const project = await uploadProjectArchive({
        description: projectDescription.trim(),
        file: selectedFile,
        name,
      });
      setProjects((current) => [
        project,
        ...current.filter((item) => item.id !== project.id),
      ]);
      setProjectLoadState("ready");
      setProjectName("");
      setProjectDescription("");
      setSelectedFile(null);
      setFileInputKey((current) => current + 1);
      setNotice(`${project.name} was prepared in a separate workspace.`);
    } catch (error) {
      setUploadError(error instanceof Error ? error.message : "Project upload failed.");
    } finally {
      setIsUploading(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span aria-hidden="true" className="brand-mark"><Icon name="findings" /></span>
          <span>SecureForge</span>
        </div>
      </header>

      <div className="workspace">
        <aside aria-label="Main navigation" className="sidebar">
          <p className="nav-section-label">Workspace</p>
          <nav className="nav-list">
            {primaryNavigation.map((item) => (
              <NavButton activePage={activePage} item={item} key={item.id} onNavigate={navigate} />
            ))}
          </nav>
          <p className="nav-section-label nav-section-label--planned">Workflow</p>
          <nav className="nav-list">
            {workflowNavigation.map((item) => (
              <NavButton activePage={activePage} item={item} key={item.id} onNavigate={navigate} />
            ))}
          </nav>
          <p className="nav-section-label nav-section-label--planned">Research</p>
          <nav className="nav-list">
            <NavButton
              activePage={activePage}
              item={{ id: "reports", label: "Reports", icon: "reports" }}
              onNavigate={navigate}
            />
          </nav>
        </aside>

        <main className="main-content">
          <div className="page-heading">
            <div>
              <p className="eyebrow">SecureForge workspace</p>
              <h1>{page.title}</h1>
              <p className="page-description">{page.description}</p>
            </div>
          </div>

          {notice && (
            <div className="status-message" role="status">
              <span>{notice}</span>
              <button aria-label="Dismiss message" className="icon-button" onClick={() => setNotice("")} type="button">×</button>
            </div>
          )}

          {activePage === "dashboard" && (
            <DashboardPage
              loadError={projectLoadError}
              loadState={projectLoadState}
              onNavigate={navigate}
              onRetry={loadProjects}
              projects={projects}
            />
          )}
          {activePage === "projects" && (
            <ProjectsPage
              description={projectDescription}
              fileInputKey={fileInputKey}
              isLoading={projectLoadState === "loading"}
              isUploading={isUploading}
              loadError={projectLoadError}
              name={projectName}
              onFileChange={setSelectedFile}
              onDescriptionChange={setProjectDescription}
              onNameChange={setProjectName}
              onRetry={loadProjects}
              onSubmit={handleUploadProject}
              projects={projects}
              selectedFile={selectedFile}
              uploadError={uploadError}
            />
          )}
          {activePage === "analyses" && <AnalysesPage onNavigate={navigate} />}
          {activePage === "findings" && <FindingsPage onNavigate={navigate} />}
          {activePage === "patch" && <PatchReviewPage onNavigate={navigate} />}
          {activePage === "verification" && <VerificationPage onNavigate={navigate} />}
          {activePage === "reports" && <ReportsPage />}
        </main>
      </div>

      <footer className="statusbar">
        <span className="status-dot" />
        <span>
          {projectLoadState === "ready"
            ? "Project API connected"
            : projectLoadState === "loading"
              ? "Connecting to project API"
              : "Project API unavailable"}
        </span>
        <span className="statusbar-spacer" />
      </footer>
    </div>
  );
}
