import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { progress, recommendations, skillGap, users } from "../services/api.js";
import { useAuth } from "../context/AuthContext.jsx";
import CourseCard from "../components/CourseCard.jsx";
import VideoSection from "../components/VideoSection.jsx";
import SearchBar from "../components/SearchBar.jsx";

export default function Dashboard() {
  const { user } = useAuth();
  const [items, setItems] = useState([]);
  const [mySkills, setMySkills] = useState([]);
  const [percentReady, setPercentReady] = useState(null);
  const [topPicks, setTopPicks] = useState([]);
  const [noGoal, setNoGoal] = useState(false);

  useEffect(() => {
    progress.list().then((r) => setItems(r.data)).catch(() => {});
    users.mySkills().then((r) => setMySkills(r.data)).catch(() => {});
    recommendations.get({ top_n: 3 }).then((r) => setTopPicks(r.data)).catch(() => {});
    skillGap.get()
      .then((r) => setPercentReady(r.data.percent_ready))
      .catch((err) => { if (err?.response?.status === 400) setNoGoal(true); });
  }, []);

  function markComplete(courseId, done) {
    progress.update({ course_id: courseId, status: done ? "completed" : "in_progress", percent_complete: done ? 100 : 50 })
      .then(() => progress.list().then((r) => setItems(r.data)));
  }

  const completed = items.filter((i) => i.status === "completed").length;
  const inProgress = items.filter((i) => i.status !== "completed").length;
  const completedIds = new Set(items.filter((i) => i.status === "completed").map((i) => i.course_id));

  return (
    <div className="wrap">
      {noGoal && (
        <div className="card">
          <p>You haven't set a career goal yet, so most of this won't have anything to show.</p>
          <Link to="/onboarding"><button className="primary">Set up your profile →</button></Link>
        </div>
      )}

      <SearchBar completedIds={completedIds} onToggleComplete={markComplete} />

      <div className="card">
        <h2>Your Progress</h2>
        <div className="stat-grid">
          <div className="stat"><b>{completed}</b><span>Completed</span></div>
          <div className="stat"><b>{inProgress}</b><span>In Progress</span></div>
          <div className="stat"><b>{mySkills.length}</b><span>Skills Acquired</span></div>
          <div className="stat"><b>{percentReady != null ? `${Math.round(percentReady)}%` : "-"}</b><span>Roadmap %</span></div>
        </div>
      </div>

      {topPicks.length > 0 && (
        <div className="card">
          <h2>Top picks right now</h2>
          {topPicks.map((r) => (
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
      )}

      {user?.career_goal && (
        <div className="card">
          <h2>Videos for {user.career_goal}</h2>
          <VideoSection query={user.career_goal} maxResults={6} />
        </div>
      )}
    </div>
  );
}
