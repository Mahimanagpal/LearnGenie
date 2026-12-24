import { useEffect, useRef } from "react";

/** Plays a YouTube video inside the app using YouTube's own embedded player.
 *  Nothing is downloaded or hosted by us - the iframe streams from YouTube.
 *  `onClose` must be a stable function (wrap it in useCallback). */
export default function VideoPlayer({ video, onClose }) {
  const closeBtn = useRef(null);

  useEffect(() => {
    const previouslyFocused = document.activeElement;
    closeBtn.current?.focus();
    const onKey = (e) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("keydown", onKey);
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = prevOverflow;
      previouslyFocused?.focus?.();
    };
  }, [onClose]);

  const src = `${video.embed_url}?autoplay=1&rel=0&modestbranding=1`;

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={video.title}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-head">
          <div className="modal-title">{video.title}</div>
          <button ref={closeBtn} className="ghost small" onClick={onClose}>Close</button>
        </div>
        <div className="player">
          <iframe
            src={src}
            title={video.title}
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
            allowFullScreen
            referrerPolicy="strict-origin-when-cross-origin"
          />
        </div>
        <div className="modal-foot">
          <span>{video.channel}</span>
          <a href={video.url} target="_blank" rel="noreferrer">Watch on YouTube</a>
        </div>
      </div>
    </div>
  );
}
