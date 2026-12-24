import { useCallback, useEffect, useRef, useState } from "react";
import { videos, progress } from "../services/api.js";
import VideoCard from "./VideoCard.jsx";
import VideoPlayer from "./VideoPlayer.jsx";

// Learner-facing copy. The technical reason (e.g. missing API key) is logged to the console.
const FRIENDLY = {
  not_configured: "Live video search isn't switched on yet.",
  invalid_key: "Live video search isn't available right now.",
  quota_exceeded: "Live video search has hit today's limit.",
};

/** Finds existing YouTube tutorials for a skill/topic and plays them in-app.
 *  Used on Dashboard, Skill Gap, Roadmap, course cards and the Video Browser.
 *  `lazy` shows a button first and only calls the API when it's clicked
 *  (saves YouTube quota on pages that list many skills). */
export default function VideoSection({ query, maxResults = 6, lazy = false, label }) {
  const [state, setState] = useState(lazy ? "idle" : "loading");
  const [results, setResults] = useState([]);
  const [info, setInfo] = useState(null); // { message, fallbackUrl }
  const [playing, setPlaying] = useState(null);
  const latestRequest = useRef(0);

  const load = useCallback(async () => {
    if (!query) return;
    const requestId = ++latestRequest.current;
    setState("loading");
    setInfo(null);
    try {
      const { data } = await videos.search(query, maxResults);
      if (requestId !== latestRequest.current) return; // a newer search replaced this one
      setResults(data.results || []);
      if (data.error) console.warn("[videos]", data.error, data.detail);
      setInfo(data.detail || data.fallback_url
        ? { message: FRIENDLY[data.error] || data.detail, fallbackUrl: data.fallback_url }
        : null);
      setState("done");
    } catch {
      if (requestId !== latestRequest.current) return;
      setResults([]);
      setInfo({ message: "Couldn't load videos right now." });
      setState("error");
    }
  }, [query, maxResults]);

  useEffect(() => {
    if (!lazy) load();
    else setState("idle");
    return () => { latestRequest.current++; };
  }, [query, lazy, load]);

  const closePlayer = useCallback(() => setPlaying(null), []);

  function handlePlay(video) {
    setPlaying(video);
    // Feeds Admin > Recent Activity and the engagement analytics. Never blocks playback.
    progress.logActivity({
      activity_type: "watched",
      resource: `youtube:${video.video_id}`,
      meta: video.title,
    }).catch(() => {});
  }

  if (state === "idle") {
    return (
      <button className="ghost small" onClick={load}>
        ▶ {label || `Show videos for "${query}"`}
      </button>
    );
  }

  if (state === "loading") return <p className="note">Loading videos...</p>;

  return (
    <>
      {results.length > 0 && (
        <div className="video-grid">
          {results.map((v) => (
            <VideoCard key={v.video_id} video={v} onPlay={handlePlay} />
          ))}
        </div>
      )}
      {info && (info.message || info.fallbackUrl) && (
        <p className="note">
          {info.message}{" "}
          {info.fallbackUrl && (
            <a href={info.fallbackUrl} target="_blank" rel="noreferrer">Search YouTube directly</a>
          )}
          {state === "error" && (
            <button className="ghost small" style={{ marginLeft: 8 }} onClick={load}>Retry</button>
          )}
        </p>
      )}
      {playing && <VideoPlayer video={playing} onClose={closePlayer} />}
    </>
  );
}
