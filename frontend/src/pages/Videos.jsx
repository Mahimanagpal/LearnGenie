import { useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";
import VideoSection from "../components/VideoSection.jsx";

export default function Videos() {
  const { user } = useAuth();
  const [query, setQuery] = useState(user?.career_goal || "Python");
  const [searchTerm, setSearchTerm] = useState(query);

  function handleSubmit(e) {
    e.preventDefault();
    setSearchTerm(query);
  }

  return (
    <div className="wrap">
      <div className="card">
        <h2>Video Browser</h2>
        <p className="sub">Find free YouTube tutorials on any skill or topic. Videos play right here using the YouTube player; nothing is downloaded.</p>
        <form onSubmit={handleSubmit} style={{ display: "flex", gap: 8, marginTop: 10 }}>
          <input type="text" value={query} onChange={(e) => setQuery(e.target.value)}
                 placeholder="e.g. React hooks, SQL joins, Docker..." />
          <button className="primary" style={{ marginTop: 0 }} type="submit">Search</button>
        </form>
      </div>
      <div className="card">
        <h2>Results for "{searchTerm}"</h2>
        <VideoSection query={searchTerm} maxResults={9} />
      </div>
    </div>
  );
}
