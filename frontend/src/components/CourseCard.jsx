import { useState } from "react";
import { progress } from "../services/api.js";
import VideoSection from "./VideoSection.jsx";

export default function CourseCard({ course, score, reason, completed, onToggleComplete }) {
  const [showVideos, setShowVideos] = useState(false);

  const links = course.links || [];
  const primary = links.find((l) => l.primary);
  const alternatives = links.filter((l) => !l.primary && l.kind !== "video" && l.kind !== "recommended");
  const recommended = links.filter((l) => l.kind === "recommended");

  function trackClick(link) {
    // Never blocks navigation; shows up in Admin > Recent Activity.
    progress.logActivity({
      activity_type: "clicked",
      resource: `course:${course.id}`,
      meta: `${link.platform}${link.kind === "direct" ? "" : " (search)"}`,
    }).catch(() => {});
  }

  return (
    <div className="course">
      <div className="course-top">
        <div className="course-title">{course.title}</div>
        {score != null && <div className="match">{Math.round(score * 100)}% match</div>}
      </div>
      <div className="tags">
        {(course.skills || []).map((s) => (
          <span className="tag" key={s}>{s}</span>
        ))}
      </div>
      <div className="meta">
        {course.difficulty_level}
        {course.duration_hours ? ` · ${course.duration_hours}h` : ""}
        {course.platform ? ` · ${course.platform}` : ""}
      </div>
      {reason && <div className="reason">{reason}</div>}

      <div className="row-btns">
        {primary ? (
          <a className="btn-link accent" href={primary.url} target="_blank" rel="noreferrer"
             title={primary.kind === "search"
               ? `Opens a ${primary.platform} search for this course`
               : `Opens the course on ${primary.platform}`}
             onClick={() => trackClick(primary)}>
            {primary.label}
          </a>
        ) : (
          // Older API responses without `links`
          course.course_url && (
            <a className="btn-link accent" href={course.course_url} target="_blank" rel="noreferrer">
              View course
            </a>
          )
        )}
        <button className="ghost small" aria-expanded={showVideos}
                onClick={() => setShowVideos((v) => !v)}>
          {showVideos ? "Hide videos" : "▶ Free videos"}
        </button>
        {onToggleComplete && (
          <button className="ghost small" onClick={() => onToggleComplete(course.id, !completed)}>
            {completed ? "✓ Completed" : "Mark complete"}
          </button>
        )}
      </div>

      {alternatives.length > 0 && (
        <div className="course-links">
          <span>Also look on</span>
          {alternatives.map((l) => (
            <a key={l.platform} className="btn-link" href={l.url} target="_blank" rel="noreferrer"
               onClick={() => trackClick(l)}>
              {l.label}
            </a>
          ))}
        </div>
      )}

      {recommended.length > 0 && (
        <div className="course-links">
          <span>Recommended</span>
          {recommended.map((l) => (
            <a key={l.url} className="btn-link" href={l.url} target="_blank" rel="noreferrer"
               title={`${l.resource_type || "resource"} · ${l.platform}`}
               onClick={() => trackClick(l)}>
              {l.label}
            </a>
          ))}
        </div>
      )}

      {showVideos && (
        <div className="course-videos">
          <VideoSection query={course.title} maxResults={4} />
        </div>
      )}
    </div>
  );
}
