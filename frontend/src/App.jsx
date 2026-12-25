import { useEffect, useState } from "react";
import { createProject, getProjects } from "./services/api.js";

export default function App() {
  const [projects, setProjects] = useState([]);
  const [name, setName] = useState("");
  const [error, setError] = useState("");

  async function refreshProjects() {
    try {
      setProjects(await getProjects());
      setError("");
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  useEffect(() => {
    refreshProjects();
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    try {
      await createProject(name);
      setName("");
      await refreshProjects();
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  return (
    <main className="shell">
      <header>
        <p className="eyebrow">Security workspace</p>
        <h1>Hybrid Agentic Security</h1>
        <p className="subheading">
          Organize projects and review security assessments in one place.
        </p>
      </header>
      <section className="panel" aria-labelledby="projects-heading">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Workspace</p>
            <h2 id="projects-heading">Projects</h2>
          </div>
          <span className="count">{projects.length}</span>
        </div>
        <form onSubmit={handleSubmit}>
          <label htmlFor="project-name">New project</label>
          <div className="form-row">
            <input
              id="project-name"
              maxLength={200}
              onChange={(event) => setName(event.target.value)}
              placeholder="Project name"
              required
              value={name}
            />
            <button type="submit">Add project</button>
          </div>
        </form>
        {error && <p className="error" role="alert">{error}</p>}
        {projects.length === 0 ? (
          <p className="empty">No projects yet. Add one to get started.</p>
        ) : (
          <ul className="project-list">
            {projects.map((project) => (
              <li key={project.id}>
                <strong>{project.name}</strong>
                <span>{project.description || "No description"}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
      <footer>Assessment runs and patch application require explicit configuration.</footer>
    </main>
  );
}
