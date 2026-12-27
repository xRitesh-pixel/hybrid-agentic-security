import React, { useState } from "react";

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
    description: "Project and analysis activity will appear here when the workflow is connected.",
  },
  projects: {
    title: "Projects",
    description: "Create a local project draft or prepare to connect project intake.",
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
  const [projectName, setProjectName] = useState("");
  const [projectDescription, setProjectDescription] = useState("");
  const [notice, setNotice] = useState("");
  const page = pageDetails[activePage] || pageDetails.dashboard;

  function navigate(nextPage) {
    setActivePage(nextPage);
    setNotice("");
  }

  function handleCreateProject(event) {
    event.preventDefault();
    const name = projectName.trim();
    if (!name) return;

    setProjects((current) => [
      {
        id: `${Date.now()}`,
        name,
        description: projectDescription.trim(),
      },
      ...current,
    ]);
    setProjectName("");
    setProjectDescription("");
    setNotice("Local draft saved for this browser session. It was not uploaded or analyzed.");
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
          <div className="sidebar-note">Backend workflow is not connected.</div>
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
                Add project draft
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
              projectCount={projects.length}
            />
          )}
          {activePage === "projects" && (
            <ProjectsPage
              description={projectDescription}
              name={projectName}
              onDescriptionChange={setProjectDescription}
              onNameChange={setProjectName}
              onSubmit={handleCreateProject}
              projects={projects}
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
        <span>Backend not connected</span>
        <span className="statusbar-spacer" />
        <span>No analyses or verification results available</span>
      </footer>
    </div>
  );
}

function DashboardPage({ onNavigate, projectCount }) {
  return (
    <section aria-label="Workspace status" className="content-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Workspace status</p>
          <h2>{projectCount === 0 ? "No project activity yet" : "No analysis activity yet"}</h2>
        </div>
      </div>
      <EmptyState
        action={
          <button
            className="button button--primary"
            onClick={() => onNavigate("projects")}
            type="button"
          >
            View projects
          </button>
        }
        title="No analysis data available"
      >
        Project uploads, analyses, findings, and results will appear here after
        their workflows are implemented and connected.
      </EmptyState>
    </section>
  );
}

function ProjectsPage({
  description,
  name,
  onDescriptionChange,
  onNameChange,
  onSubmit,
  projects,
}) {
  return (
    <>
      <div className="page-columns">
        <section className="content-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Project intake</p>
              <h2>Create a local draft</h2>
            </div>
          </div>
          <p className="panel-description">
            This form does not upload files or create a backend project.
          </p>
          <form className="project-form" onSubmit={onSubmit}>
            <label htmlFor="project-name">Project name</label>
            <input
              id="project-name"
              maxLength={120}
              onChange={(event) => onNameChange(event.target.value)}
              placeholder="Project name"
              required
              value={name}
            />
            <label htmlFor="project-description">Description</label>
            <textarea
              id="project-description"
              maxLength={400}
              onChange={(event) => onDescriptionChange(event.target.value)}
              placeholder="Optional notes"
              rows={3}
              value={description}
            />
            <p className="field-hint">
              ZIP upload and safe project preparation are not implemented yet.
            </p>
            <button className="button button--primary" disabled={!name.trim()} type="submit">
              Save local draft
            </button>
          </form>
        </section>

        <section className="content-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Project preparation</p>
              <h2>Not available yet</h2>
            </div>
          </div>
          <EmptyState title="Project files are not processed">
            Archive validation, safe extraction, and disposable workspace
            preparation have not been implemented.
          </EmptyState>
        </section>
      </div>

      <section className="content-panel">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Current session</p>
            <h2>Local project drafts</h2>
          </div>
          <span className="count-label">{projects.length} drafts</span>
        </div>
        {projects.length === 0 ? (
          <EmptyState title="No project drafts">
            Drafts you add will appear here for this browser session only.
          </EmptyState>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th scope="col">Project</th>
                  <th scope="col">Description</th>
                  <th scope="col">State</th>
                </tr>
              </thead>
              <tbody>
                {projects.map((project) => (
                  <tr key={project.id}>
                    <td><strong>{project.name}</strong></td>
                    <td>{project.description || "—"}</td>
                    <td>Local draft · not uploaded</td>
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
