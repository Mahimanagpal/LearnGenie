import { useEffect, useState } from "react";
import { admin, videos, courses } from "../services/api.js";

const EMPTY_COURSE = {
  title: "", description: "", category_name: "", difficulty_level: "Beginner",
  duration_hours: 0, platform: "", course_url: "", skills: "", prerequisite_titles: "",
};

export default function Admin() {
  const [stats, setStats] = useState(null);
  const [activeUsers, setActiveUsers] = useState([]);
  const [logs, setLogs] = useState([]);
  const [forbidden, setForbidden] = useState(false);
  const [curated, setCurated] = useState([]);
  const [form, setForm] = useState({ url: "", skill: "", title: "" });
  const [formMsg, setFormMsg] = useState(null); // { ok: bool, text: string }

  const [courseList, setCourseList] = useState([]);
  const [courseSearch, setCourseSearch] = useState("");
  const [courseForm, setCourseForm] = useState(EMPTY_COURSE);
  const [editingId, setEditingId] = useState(null); // null = adding new
  const [courseMsg, setCourseMsg] = useState(null);

  useEffect(() => {
    admin.stats().then((r) => setStats(r.data)).catch((err) => {
      if (err?.response?.status === 403) setForbidden(true);
    });
    admin.mostActiveUsers(5).then((r) => setActiveUsers(r.data)).catch(() => {});
    admin.activityLogs(20).then((r) => setLogs(r.data)).catch(() => {});
    loadCurated();
    loadCourses();
  }, []);

  function loadCourses(q) {
    courses.list({ q: q || undefined }).then((r) => setCourseList(r.data)).catch(() => {});
  }

  function startEdit(c) {
    setEditingId(c.id);
    setCourseForm({
      title: c.title, description: c.description, category_name: c.category_name || "",
      difficulty_level: c.difficulty_level, duration_hours: c.duration_hours,
      platform: c.platform || "", course_url: c.course_url || "",
      skills: (c.skills || []).join(", "), prerequisite_titles: "",
    });
    setCourseMsg(null);
    window.scrollTo({ top: document.getElementById("course-form-card")?.offsetTop - 10, behavior: "smooth" });
  }

  function cancelEdit() {
    setEditingId(null);
    setCourseForm(EMPTY_COURSE);
    setCourseMsg(null);
  }

  async function submitCourse(e) {
    e.preventDefault();
    setCourseMsg(null);
    const payload = {
      title: courseForm.title.trim(),
      description: courseForm.description.trim(),
      category_name: courseForm.category_name.trim(),
      difficulty_level: courseForm.difficulty_level,
      duration_hours: Number(courseForm.duration_hours) || 0,
      platform: courseForm.platform.trim() || null,
      course_url: courseForm.course_url.trim() || null,
      skills: courseForm.skills.split(",").map((s) => s.trim()).filter(Boolean),
      prerequisite_titles: courseForm.prerequisite_titles.split(",").map((s) => s.trim()).filter(Boolean),
    };
    try {
      if (editingId) {
        await courses.update(editingId, payload);
        setCourseMsg({ ok: true, text: "Course updated." });
      } else {
        await courses.create(payload);
        setCourseMsg({ ok: true, text: "Course added." });
      }
      cancelEdit();
      loadCourses(courseSearch);
    } catch (err) {
      setCourseMsg({ ok: false, text: err?.response?.data?.detail || "Couldn't save that course." });
    }
  }

  async function removeCourse(id) {
    if (!confirm("Delete this course? This can't be undone.")) return;
    await courses.remove(id).catch(() => {});
    if (editingId === id) cancelEdit();
    loadCourses(courseSearch);
  }

  function loadCurated() {
    videos.curated().then((r) => setCurated(r.data)).catch(() => {});
  }

  async function addCurated(e) {
    e.preventDefault();
    setFormMsg(null);
    try {
      await videos.addCurated({
        url: form.url.trim(),
        skill: form.skill.trim(),
        title: form.title.trim() || undefined,
      });
      setForm({ url: "", skill: form.skill, title: "" });
      setFormMsg({ ok: true, text: "Video added." });
      loadCurated();
    } catch (err) {
      setFormMsg({ ok: false, text: err?.response?.data?.detail || "Couldn't add that video." });
    }
  }

  async function removeCurated(id) {
    await videos.removeCurated(id).catch(() => {});
    loadCurated();
  }

  if (forbidden) {
    return (
      <div className="wrap">
        <div className="card"><p>You don't have admin access on this account.</p></div>
      </div>
    );
  }

  return (
    <div className="wrap">
      <div className="card">
        <h2>Platform Stats</h2>
        {stats ? (
          <div className="stat-grid">
            <div className="stat"><b>{stats.total_users}</b><span>Users</span></div>
            <div className="stat"><b>{stats.total_courses}</b><span>Courses</span></div>
            <div className="stat"><b>{stats.recommendations_generated}</b><span>Recs Generated</span></div>
            <div className="stat"><b>{stats.completed_courses}</b><span>Completions</span></div>
          </div>
        ) : <p className="sub">Loading...</p>}
      </div>

      <div className="card" id="course-form-card">
        <h2>{editingId ? "Edit Course" : "Add a Course"}</h2>
        <form onSubmit={submitCourse}>
          <label>Title</label>
          <input type="text" required value={courseForm.title}
                 onChange={(e) => setCourseForm({ ...courseForm, title: e.target.value })} />
          <label>Description</label>
          <input type="text" required value={courseForm.description}
                 onChange={(e) => setCourseForm({ ...courseForm, description: e.target.value })} />
          <div className="grid">
            <div>
              <label>Category</label>
              <input type="text" required value={courseForm.category_name} placeholder="e.g. Web Development"
                     onChange={(e) => setCourseForm({ ...courseForm, category_name: e.target.value })} />
            </div>
            <div>
              <label>Difficulty</label>
              <select value={courseForm.difficulty_level}
                      onChange={(e) => setCourseForm({ ...courseForm, difficulty_level: e.target.value })}>
                <option>Beginner</option>
                <option>Intermediate</option>
                <option>Advanced</option>
              </select>
            </div>
            <div>
              <label>Duration (hours)</label>
              <input type="number" min="0" step="0.5" value={courseForm.duration_hours}
                     onChange={(e) => setCourseForm({ ...courseForm, duration_hours: e.target.value })} />
            </div>
            <div>
              <label>Platform</label>
              <input type="text" value={courseForm.platform} placeholder="e.g. Udemy"
                     onChange={(e) => setCourseForm({ ...courseForm, platform: e.target.value })} />
            </div>
          </div>
          <label>Course URL (optional)</label>
          <input type="text" value={courseForm.course_url}
                 onChange={(e) => setCourseForm({ ...courseForm, course_url: e.target.value })} />
          <label>Skills (comma-separated)</label>
          <input type="text" value={courseForm.skills} placeholder="e.g. Python, Pandas, NumPy"
                 onChange={(e) => setCourseForm({ ...courseForm, skills: e.target.value })} />
          {!editingId && (
            <>
              <label>Prerequisite skills (optional, comma-separated)</label>
              <input type="text" value={courseForm.prerequisite_titles}
                     onChange={(e) => setCourseForm({ ...courseForm, prerequisite_titles: e.target.value })} />
            </>
          )}
          {courseMsg && <p className={courseMsg.ok ? "ok" : "missing"} style={{ fontSize: ".85rem" }}>{courseMsg.text}</p>}
          <div className="row-btns" style={{ marginTop: 14 }}>
            <button className="primary" type="submit" style={{ marginTop: 0 }}>
              {editingId ? "Save changes" : "Add course"}
            </button>
            {editingId && <button type="button" className="ghost small" onClick={cancelEdit}>Cancel</button>}
          </div>
        </form>
      </div>

      <div className="card">
        <h2>All Courses</h2>
        <input type="text" value={courseSearch} placeholder="Search courses..."
               onChange={(e) => { setCourseSearch(e.target.value); loadCourses(e.target.value); }} />
        <div style={{ marginTop: 12, maxHeight: 420, overflowY: "auto" }}>
          {courseList.length === 0 && <p className="note">No courses found.</p>}
          {courseList.map((c) => (
            <div className="gap-row" key={c.id}>
              <span>{c.title} <span className="sub">({c.difficulty_level})</span></span>
              <span className="row-btns" style={{ marginTop: 0 }}>
                <button className="ghost small" onClick={() => startEdit(c)}>Edit</button>
                <button className="ghost small" onClick={() => removeCourse(c.id)}>Delete</button>
              </span>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <h2>Curated Videos</h2>
        <p className="sub">
          Paste any YouTube link to attach it to a skill. These appear first in video results
          and keep working even if the YouTube API quota runs out. Nothing is downloaded.
        </p>
        <form className="inline-form" onSubmit={addCurated} style={{ marginTop: 10 }}>
          <div>
            <label htmlFor="cv-url">YouTube link</label>
            <input id="cv-url" type="text" required value={form.url} placeholder="https://youtu.be/..."
                   onChange={(e) => setForm({ ...form, url: e.target.value })} />
          </div>
          <div>
            <label htmlFor="cv-skill">Skill</label>
            <input id="cv-skill" type="text" required value={form.skill} placeholder="Python"
                   onChange={(e) => setForm({ ...form, skill: e.target.value })} />
          </div>
          <div>
            <label htmlFor="cv-title">Title (optional with API key)</label>
            <input id="cv-title" type="text" value={form.title}
                   onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </div>
          <button className="primary" type="submit">Add video</button>
        </form>
        {formMsg && <p className={formMsg.ok ? "ok" : "missing"} style={{ fontSize: ".85rem" }}>{formMsg.text}</p>}
        {curated.length === 0 && <p className="note" style={{ marginTop: 10 }}>No curated videos yet.</p>}
        {curated.map((v) => (
          <div className="gap-row" key={v.id}>
            <span>
              <a href={`https://www.youtube.com/watch?v=${v.video_id}`} target="_blank" rel="noreferrer">{v.title}</a>
              {" "}<span className="tag">{v.skill}</span>
            </span>
            <button className="ghost small" onClick={() => removeCurated(v.id)}>Remove</button>
          </div>
        ))}
      </div>

      <div className="card">
        <h2>Most Active Learners</h2>
        {activeUsers.length === 0 && <p className="note">No activity recorded yet.</p>}
        {activeUsers.map((u) => (
          <div className="gap-row" key={u.user_id}>
            <span>{u.name || u.email || `User #${u.user_id}`}</span>
            <span className="ok">{u.engagement_score.toFixed(1)} pts</span>
          </div>
        ))}
      </div>

      <div className="card">
        <h2>Recent Activity</h2>
        {logs.length === 0 && <p className="note">No activity logged yet.</p>}
        {logs.map((l, idx) => (
          <div className="gap-row" key={idx}>
            <span>{l.user_name || l.user_email || `User #${l.user_id}`} — {l.type} {l.resource ? `(${l.resource})` : ""}</span>
            <span className="sub">{new Date(l.timestamp).toLocaleString()}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
