import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { roadmap } from "../services/api.js";
import CourseCard from "../components/CourseCard.jsx";
import VideoSection from "../components/VideoSection.jsx";

const STATUS_LABEL = {
  completed: "✓ Completed",
  in_progress: "▶ In progress / available",
  locked: "🔒 Locked until prerequisite completed",
};

export default function Roadmap() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    roadmap.get().then((r) => setData(r.data)).catch((err) => setError(err));
  }, []);

  if (error) {
    return (
      <div className="wrap">
        <div className="card">
          <p>Set a career goal first to generate your roadmap.</p>
          <Link to="/onboarding"><button className="primary">Set up your profile →</button></Link>
        </div>
      </div>
    );
  }

  if (!data) return <div className="wrap"><p className="sub">Loading...</p></div>;

  return (
    <div className="wrap">
      <div className="card">
        <h2>Your Learning Roadmap — {data.goal}</h2>
        {data.phases.map((p) => (
          <div className={"phase " + (p.status === "completed" ? "done" : p.status === "in_progress" ? "active" : "")} key={p.phase}>
            <h3>Phase {p.phase}: {p.skill}</h3>
            <div className="st">{STATUS_LABEL[p.status] || p.status}</div>

            {p.suggested_courses && p.suggested_courses.length > 0 && (
              <div style={{ marginTop: 10 }}>
                {p.suggested_courses.map((c) => (
                  <CourseCard key={c.id} course={c} />
                ))}
              </div>
            )}

            {p.status !== "completed" && (
              <div style={{ marginTop: 6 }}>
                <VideoSection query={p.skill} maxResults={4} lazy />
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
