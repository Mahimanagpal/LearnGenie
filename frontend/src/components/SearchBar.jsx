import { useState } from "react";
import { courses } from "../services/api.js";
import CourseCard from "./CourseCard.jsx";

const QUICK_SEARCHES = ["SQL", "HTML", "Python", "JavaScript", "React", "Docker", "Git", "Machine Learning"];
const PAGE = 5;

export default function SearchBar({ completedIds, onToggleComplete }) {
  const [text, setText] = useState("");
  const [active, setActive] = useState("");       // the query that produced `results`
  const [results, setResults] = useState(null);   // null = nothing searched yet
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);
  const [shown, setShown] = useState(PAGE);

  function run(q) {
    const query = q.trim();
    if (!query) return;
    setText(query);
    setActive(query);
    setLoading(true);
    setError(false);
    setShown(PAGE);
    courses.list({ q: query })
      .then((r) => setResults(r.data))
      .catch(() => { setResults([]); setError(true); })
      .finally(() => setLoading(false));
  }

  function clear() {
    setText("");
    setActive("");
    setResults(null);
    setError(false);
  }

  return (
    <div className="card">
      <h2>Search courses</h2>
      <form className="search-form" role="search" onSubmit={(e) => { e.preventDefault(); run(text); }}>
        <input type="text" value={text} onChange={(e) => setText(e.target.value)}
               placeholder="Search by skill, topic or title..." aria-label="Search courses" />
        <button className="primary" type="submit" disabled={!text.trim()}>Search</button>
      </form>

      <div className="chips" aria-label="Quick searches">
        {QUICK_SEARCHES.map((q) => (
          <button key={q} type="button" className={"chip" + (active === q ? " on" : "")}
                  aria-pressed={active === q} onClick={() => run(q)}>
            {q}
          </button>
        ))}
      </div>

      {loading && <p className="sub">Searching...</p>}
      {error && <div className="error-box">Couldn't reach the server. Please try again.</div>}

      {!loading && results && (
        <>
          <div className="search-results-head">
            <span className="sub" style={{ marginTop: 0 }}>
              {results.length === 0 ? "No courses found" : `${results.length} course${results.length === 1 ? "" : "s"} for "${active}"`}
            </span>
            <button className="ghost small" onClick={clear}>Clear</button>
          </div>
          {results.slice(0, shown).map((c) => (
            <CourseCard key={c.id} course={c}
                        completed={completedIds?.has(c.id)}
                        onToggleComplete={onToggleComplete} />
          ))}
          {results.length > shown && (
            <button className="ghost small" onClick={() => setShown((n) => n + PAGE)}>
              Show more ({results.length - shown} left)
            </button>
          )}
        </>
      )}
    </div>
  );
}
