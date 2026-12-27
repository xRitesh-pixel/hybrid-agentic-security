import React, { useCallback, useEffect, useState } from "react";
import { getProjects, uploadProjectArchive } from "./services/api.js";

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
    description: "Upload a ZIP archive to validate and prepare a separate project workspace.",
  },
  analyses: {
    title: "Analyses",
    description: "Analysis records will appear here when analysis execution is implemented.",
  },
  findings: {
    title: "Findings",
    description: "Finding evidence will appear here after a real analysis has run.",
  },
  patch: {
    title: "Patch review",
    description: "Generated patches will be available here after patch generation is implemented.",
  },
  verification: {
    title: "Verification",
    description: "Verification results will appear here after test execution is implemented.",
  },
  reports: {
    title: "Reports",
    description: "Evaluation results will appear here after experiments have been run.",
  },
};

function Icon({ name }) {
  const paths = {
    dashboard: "M3 3h7v7H3zM14 3h7v7h-7zM14 14h7v7h-7zM3 14h7v7H3z",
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

function App() {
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
      setProjectLoadError(
        error instanceof Error ? error.message : "Could not load projects.",
      );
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
      setUploadError(
        error instanceof Error ? error.message : "Project upload failed.",
      );
    } finally {
      setIsUploading(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span aria-hidden="true" className="brand-mark">
            <Icon name="findings" />
          </span>
          <span>SecureForge</span>
        </div>
      </header>

      <div className="workspace">
        <aside aria-label="Main navigation" className="sidebar">
          <p className="nav-section-label">Workspace</p>
          <nav className="nav-list">
            {primaryNavigation.map((item) => (
              <NavButton
                activePage={activePage}
                item={item}
                key={item.id}
                onNavigate={navigate}
              />
            ))}
          </nav>

          <p className="nav-section-label nav-section-label--planned">Workflow</p>
          <nav className="nav-list">
            {workflowNavigation.map((item) => (
              <NavButton
                activePage={activePage}
                item={item}
                key={item.id}
                onNavigate={navigate}
              />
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
          <div className="sidebar-note">
            Project intake is connected; analysis is not.
          </div>
        </aside>

        <main className="main-content">
          <div className="page-heading">
            <div>
              <p className="eyebrow">SecureForge workspace</p>
              <h1>{page.title}</h1>
              <p className="page-description">{page.description}</p>
            </div>
            {activePage === "projects" && (
              <button
                className="button button--primary"
                onClick={() => document.getElementById("project-name")?.focus()}
                type="button"
              >
                Add project
              </button>
            )}
          </div>

          {notice && (
            <div className="status-message" role="status">
              <span>{notice}</span>
              <button
                aria-label="Dismiss message"
                className="icon-button"
                onClick={() => setNotice("")}
                type="button"
              >
                ×
              </button>
            </div>
          )}

          {activePage === "dashboard" && (
            <DashboardPage
              onNavigate={navigate}
              onRetry={loadProjects}
              projectLoadError={projectLoadError}
              projectLoadState={projectLoadState}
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
          {activePage === "findings" && <FindingsPage />}
          {activePage === "patch" && <PatchReviewPage />}
          {activePage === "verification" && <VerificationPage />}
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
        <span>Project intake only · analysis is not connected</span>
      </footer>
    </div>
  );
}

function DashboardPage({
  onNavigate,
  onRetry,
  projectLoadError,
  projectLoadState,
  projects,
}) {
  if (projectLoadState === "loading") {
    return (
      <section className="content-panel">
        <p className="loading-state">Loading projects…</p>
      </section>
    );
  }

  if (projectLoadState === "error") {
    return (
      <section className="content-panel">
        <div className="alert alert--error" role="alert">
          <strong>Could not load project data</strong>
          <p>{projectLoadError}</p>
        </div>
        <button className="button button--secondary" onClick={onRetry} type="button">
          Retry
        </button>
      </section>
    );
  }

  const preparedCount = projects.filter((project) => project.workspace_ready).length;

  return (
    <>
      <section aria-label="Workspace summary" className="summary-grid">
        <SummaryCard icon="folder" label="Projects" value={projects.length} />
        <SummaryCard icon="verification" label="Prepared workspaces" value={preparedCount} />
      </section>

      <section className="content-panel">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Workspace</p>
            <h2>Projects</h2>
          </div>
          <button
            className="text-button"
            onClick={() => onNavigate("projects")}
            type="button"
          >
            View projects
          </button>
        </div>
        {projects.length === 0 ? (
          <EmptyState
            action={
              <button
                className="button button--primary"
                onClick={() => onNavigate("projects")}
                type="button"
              >
                Upload a project
              </button>
            }
            title="No projects yet"
          >
            Upload a ZIP archive to create the first prepared project workspace.
          </EmptyState>
        ) : (
          <ProjectTable projects={projects.slice(0, 5)} />
        )}
      </section>

      <section className="content-panel">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Next workflow stage</p>
            <h2>Analysis is not connected</h2>
          </div>
        </div>
        <p className="panel-description">
          Uploaded projects are prepared only. No scanners or analysis jobs run.
        </p>
      </section>
    </>
  );
}

function SummaryCard({ icon, label, value }) {
  return (
    <article className="summary-card">
      <div className="summary-card-heading">
        <span className="summary-icon"><Icon name={icon} /></span>
        <span>{label}</span>
      </div>
      <strong className="summary-value">{value}</strong>
    </article>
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
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Project intake</p>
              <h2>Upload a ZIP archive</h2>
            </div>
          </div>
          <p className="panel-description">
            The archive is validated and extracted into a separate per-project
            workspace. Project code is not executed.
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
            <p className="field-hint">
              Limits: 100 MiB archive, 250 MiB expanded, 15,000 entries.
              Symbolic links and unsafe paths are rejected.
            </p>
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
              {isUploading ? "Uploading and preparing…" : "Upload and prepare"}
            </button>
          </form>
        </section>

        <section className="content-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Project preparation</p>
              <h2>Archive safety checks</h2>
            </div>
          </div>
          <ul className="preparation-list">
            <li>ZIP format and compressed size checked</li>
            <li>Entry count and expanded size bounded</li>
            <li>Absolute paths, traversal, and symlinks rejected</li>
            <li>Files extracted to a separate project workspace</li>
          </ul>
          <p className="field-hint">
            This step does not run scanners, install dependencies, or execute project code.
          </p>
        </section>
      </div>

      <section className="content-panel">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Workspace</p>
            <h2>Projects</h2>
          </div>
          <span className="count-label">{projects.length} projects</span>
        </div>
        {loadError && (
          <div className="alert alert--error" role="alert">
            <strong>Could not load project records</strong>
            <p>{loadError}</p>
            <button className="button button--secondary" onClick={onRetry} type="button">
              Retry
            </button>
          </div>
        )}
        {isLoading ? (
          <p className="loading-state">Loading projects…</p>
        ) : projects.length === 0 && !loadError ? (
          <EmptyState title="No projects yet">
            Uploaded project archives will be listed here.
          </EmptyState>
        ) : (
          <ProjectTable projects={projects} />
        )}
      </section>
    </>
  );
}

function ProjectTable({ projects }) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th scope="col">Project</th>
            <th scope="col">Archive</th>
            <th scope="col">Created</th>
            <th scope="col">Workspace</th>
          </tr>
        </thead>
        <tbody>
          {projects.map((project) => (
            <tr key={project.id}>
              <td>
                <strong>{project.name}</strong>
                <span className="table-subtext">{project.description || "No description"}</span>
              </td>
              <td>{project.archive_name || "Not uploaded"}</td>
              <td>{formatTime(project.created_at)}</td>
              <td>{project.workspace_ready ? "Prepared" : "Not prepared"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function formatTime(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "—"
    : date.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
}

function AnalysesPage({ onNavigate }) {
  return (
    <EmptyPage
      action={
        <button
          className="button button--secondary"
          onClick={() => onNavigate("projects")}
          type="button"
        >
          View projects
        </button>
      }
      description="Analysis execution and scanner integration are not implemented. No analyses have been run."
      title="No analyses available"
    />
  );
}

function FindingsPage() {
  return (
    <EmptyPage
      description="Finding evidence will appear here after scanner integration and a real analysis run."
      title="No findings available"
    />
  );
}

function PatchReviewPage() {
  return (
    <EmptyPage
      description="Patch generation and unified-diff review are not implemented yet."
      title="No patches available"
    />
  );
}

function VerificationPage() {
  return (
    <EmptyPage
      description="Security tests, regression tests, and isolated container verification have not been run."
      title="No verification results"
    />
  );
}

function ReportsPage() {
  return (
    <EmptyPage
      description="No evaluation dataset or experiment results are available. Metrics will be shown only after real runs are recorded."
      title="No evaluation results"
    />
  );
}

function EmptyPage({ action, description, title }) {
  return (
    <section className="content-panel">
      <EmptyState action={action} title={title}>
        {description}
      </EmptyState>
    </section>
  );
}

export default App;
