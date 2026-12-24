import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { skillGap, roadmap, progress } from "../services/api.js";
import CourseCard from "../components/CourseCard.jsx";
import VideoSection from "../components/VideoSection.jsx";
import GrowthChart from "../components/GrowthChart.jsx";

export default function SkillGap() {
  const [data, setData] = useState(null);
  const [coursesBySkill, setCoursesBySkill] = useState({});
  const [growth, setGrowth] = useState(null);
  const [completedIds, setCompletedIds] = useState(new Set());
  const [error, setError] = useState(null);

  function load() {
    skillGap.get().then((r) => setData(r.data)).catch((err) => setError(err));
    skillGap.growth().then((r) => setGrowth(r.data)).catch(() => {});
    progress.list().then((r) => {
      setCompletedIds(new Set(r.data.filter((i) => i.status === "completed").map((i) => i.course_id)));
    }).catch(() => {});
  }

  useEffect(() => {
    load();
    // The roadmap endpoint already computes suggested courses per skill phase —
    // reuse that instead of a separate lookup.
    roadmap.get().then((r) => {
      const map = {};
      r.data.phases.forEach((p) => { map[p.skill] = p.suggested_courses; });
      setCoursesBySkill(map);
    }).catch(() => {});
  }, []);

  // Marking a course complete earns its skills, so refresh the gap and the growth chart.
  function markComplete(courseId, done) {
    progress.update({ course_id: courseId, status: done ? "completed" : "in_progress", percent_complete: done ? 100 : 50 })
      .then(load);
  }

  if (error) {
    return (
      <div className="wrap">
        <div className="card">
          <p>Set a career goal first to see your skill gap.</p>
          <Link to="/onboarding"><button className="primary">Set up your profile →</button></Link>
        </div>
      </div>
    );
  }

  if (!data) return <div className="wrap"><p className="sub">Loading...</p></div>;

  const missing = data.items.filter((i) => !i.available);

  return (
    <div className="wrap">
      <div className="card">
        <h2>Skill Gap — {data.goal}</h2>
        <p className="sub">{Math.round(data.percent_ready)}% ready</p>
        {data.items.map((i) => (
          <div className="gap-row" key={i.skill}>
            <span>{i.skill}</span>
            <span className={i.available ? "ok" : "missing"}>
              {i.available ? "✓ Available" : "✗ Missing"}
            </span>
          </div>
        ))}
      </div>

      <GrowthChart growth={growth} />

      {missing.length === 0 ? (
        <div className="card"><p className="sub">No gaps — you're fully covered! 🎉</p></div>
      ) : (
        missing.map((i) => (
          <div className="card" key={i.skill}>
            <h2>{i.skill}</h2>
            {(coursesBySkill[i.skill] || []).slice(0, 2).map((c) => (
              <CourseCard key={c.id} course={c} completed={completedIds.has(c.id)} onToggleComplete={markComplete} />
            ))}
            {(!coursesBySkill[i.skill] || coursesBySkill[i.skill].length === 0) && (
              <p className="note">No matching courses in the catalog yet for this skill.</p>
            )}
            <VideoSection query={i.skill} maxResults={4} lazy />
          </div>
        ))
      )}
    </div>
  );
}
