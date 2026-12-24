export default function VideoCard({ video, onPlay }) {
  return (
    <button type="button" className="video-card" onClick={() => onPlay(video)}
            aria-label={`Play ${video.title}`}>
      <div className="vthumb">
        {video.thumbnail && <img src={video.thumbnail} alt="" loading="lazy" />}
        <span className="play" aria-hidden="true">▶</span>
        {video.duration && <span className="vdur">{video.duration}</span>}
      </div>
      <div className="vbody">
        <div className="vtitle">{video.title}</div>
        <div className="vchannel">
          {video.channel && <span>{video.channel}</span>}
          {video.source === "curated" && <span className="vbadge">Recommended</span>}
        </div>
      </div>
    </button>
  );
}
