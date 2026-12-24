import { useEffect, useState } from "react";
import { recommendations, progress } from "../services/api.js";
import CourseCard from "../components/CourseCard.jsx";

export default function Recommendations() {
  const [recs, setRecs] = useState([]);
  const [completedIds, setCompletedIds] = useState(new Set());
  const [difficulty, setDifficulty] = useState("any");
  const [loading, setLoading] = useState(true);

  function load(diff) {
    setLoading(true);
    recommendations.get({ top_n: 15, difficulty: diff === "any" ? undefined : diff })
      .then((r) => setRecs(r.data))
      .catch(() => setRecs([]))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load(difficulty);
    progress.list().then((r) => {
      setCompletedIds(new Set(r.data.filter((i) => i.status === "completed").map((i) => i.course_id)));
    }).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function markComplete(courseId, done) {
    progress.update({ course_id: courseId, status: done ? "completed" : "in_progress", percent_complete: done ? 100 : 50 })
      .then(() => {
        setCompletedIds((prev) => {
          const next = new Set(prev);
          if (done) next.add(courseId); else next.delete(courseId);
          return next;
        });
      });
  }

  return (
    <div className="wrap">
      <div className="card">
        <h2>Recommended For You</h2>
        <label>Difficulty</label>
        <select value={difficulty} onChange={(e) => { setDifficulty(e.target.value); load(e.target.value); }}>
          <option value="any">Any</option>
          <option value="Beginner">Beginner</option>
          <option value="Intermediate">Intermediate</option>
          <option value="Advanced">Advanced</option>
        </select>

        {loading && <p className="note" style={{ marginTop: 12 }}>Loading...</p>}
        {!loading && recs.length === 0 && (
          <p className="note" style={{ marginTop: 12 }}>
            No recommendations yet — set your skills and a career goal in Onboarding first.
          </p>
        )}
        <div style={{ marginTop: 12 }}>
          {recs.map((r) => (
            <CourseCard
              key={r.course.id}
              course={r.course}
              score={r.score}
              reason={r.reason}
              completed={completedIds.has(r.course.id)}
              onToggleComplete={markComplete}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
