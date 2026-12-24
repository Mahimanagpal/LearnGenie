import { useEffect, useState } from "react";
import { library } from "../services/api.js";
import { useAuth } from "../context/AuthContext.jsx";

const MAX_MB = 500;

function formatSize(bytes) {
  if (bytes >= 1024 * 1024 * 1024) return (bytes / (1024 * 1024 * 1024)).toFixed(2) + " GB";
  if (bytes >= 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  return Math.round(bytes / 1024) + " KB";
}

export default function Library() {
  const { user } = useAuth();
  const [resources, setResources] = useState([]);
  const [search, setSearch] = useState("");
  const [skillFilter, setSkillFilter] = useState("");

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [skill, setSkill] = useState("");
  const [file, setFile] = useState(null);
  const [progressPct, setProgressPct] = useState(null);
  const [error, setError] = useState("");

  function load() {
    library.list({ q: search || undefined, skill: skillFilter || undefined })
      .then((r) => setResources(r.data))
      .catch(() => setResources([]));
  }

  useEffect(() => { load(); }, [search, skillFilter]); // eslint-disable-line react-hooks/exhaustive-deps

  function handleFileChange(e) {
    const f = e.target.files[0];
    setError("");
    if (f && f.size > MAX_MB * 1024 * 1024) {
      setError(`That file is ${formatSize(f.size)} — the limit is ${MAX_MB}MB.`);
      setFile(null);
      e.target.value = "";
      return;
    }
    setFile(f || null);
  }

  async function handleUpload(e) {
    e.preventDefault();
    if (!file) { setError("Choose a PDF first."); return; }
    setError("");
    setProgressPct(0);

    const formData = new FormData();
    formData.append("file", file);
    formData.append("title", title || file.name);
    if (description) formData.append("description", description);
    if (skill) formData.append("skill", skill);

    try {
      await library.upload(formData, (evt) => {
        if (evt.total) setProgressPct(Math.round((evt.loaded / evt.total) * 100));
      });
      setTitle(""); setDescription(""); setSkill(""); setFile(null);
      document.getElementById("library-file-input").value = "";
      setProgressPct(null);
      load();
    } catch (err) {
      setError(err?.response?.data?.detail || "Upload failed.");
      setProgressPct(null);
    }
  }

  async function handleDelete(id) {
    if (!confirm("Delete this resource?")) return;
    try {
      await library.remove(id);
      load();
    } catch (err) {
      setError(err?.response?.data?.detail || "Couldn't delete this.");
    }
  }

  return (
    <div className="wrap">
      <div className="card">
        <h2>Shared Resource Library</h2>
        <p className="sub">Upload and browse PDFs (notes, cheat sheets, slides) shared by learners. Max {MAX_MB}MB per file.</p>

        <form onSubmit={handleUpload}>
          <label>Title</label>
          <input type="text" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. React Hooks Cheat Sheet" />
          <label>Related skill (optional)</label>
          <input type="text" value={skill} onChange={(e) => setSkill(e.target.value)} placeholder="e.g. React" />
          <label>Description (optional)</label>
          <input type="text" value={description} onChange={(e) => setDescription(e.target.value)} />
          <label>PDF file</label>
          <input id="library-file-input" type="file" accept="application/pdf" onChange={handleFileChange} />

          {error && <div className="error-box">{error}</div>}
          {progressPct !== null && (
            <p className="note" style={{ marginTop: 8 }}>Uploading... {progressPct}%</p>
          )}
          <button className="primary" type="submit" disabled={progressPct !== null}>
            {progressPct !== null ? "Uploading..." : "Upload"}
          </button>
        </form>
      </div>

      <div className="card">
        <div className="grid">
          <div>
            <label>Search</label>
            <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Title or description..." />
          </div>
          <div>
            <label>Filter by skill</label>
            <input type="text" value={skillFilter} onChange={(e) => setSkillFilter(e.target.value)} placeholder="e.g. Python" />
          </div>
        </div>

        <div style={{ marginTop: 14 }}>
          {resources.length === 0 && <p className="note">No resources yet — be the first to upload one.</p>}
          {resources.map((r) => (
            <div className="course" key={r.id}>
              <div className="course-top">
                <div className="course-title">{r.title}</div>
                <div className="meta">{formatSize(r.size_bytes)}</div>
              </div>
              {r.skill && <div className="tags"><span className="tag">{r.skill}</span></div>}
              {r.description && <div className="reason">{r.description}</div>}
              <div className="meta">
                Uploaded by {r.uploaded_by_name || "someone"} · {new Date(r.uploaded_at).toLocaleDateString()} · {r.download_count} download{r.download_count === 1 ? "" : "s"}
              </div>
              <div className="row-btns">
                <a className="ghost small" style={{ display: "inline-block" }}
                   href={library.downloadUrl(r.id)} target="_blank" rel="noreferrer">
                  Download
                </a>
                {user && (user.id === r.uploaded_by_user_id || user.role === "admin") && (
                  <button className="ghost small" onClick={() => handleDelete(r.id)}>Delete</button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
