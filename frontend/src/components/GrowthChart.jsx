import { useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useTheme } from "../context/ThemeContext.jsx";

// Recharts draws SVG, so it can't read CSS variables reliably; keep the two palettes here,
// matching index.css: dark = navy/purple, light = beige/maroon/sage.
const COLORS = {
  dark:  { grid: "#2e3568", text: "#9d9ac2", acquired: "#b79cfb", in_progress: "#e0a458", missing: "#3a4178", accent: "#8b5cf6", tip: "#1e2550" },
  light: { grid: "#d9c9a8", text: "#7c6a55", acquired: "#7c9473", in_progress: "#b8752e", missing: "#e3d6b8", accent: "#7a2838", tip: "#fffbf3" },
};

export default function GrowthChart({ growth }) {
  const { theme } = useTheme();
  const c = COLORS[theme] || COLORS.dark;
  const [view, setView] = useState("skills");
  if (!growth) return null;

  const skillData = growth.skills.map((s) => ({ ...s, progress: Math.round(s.progress) }));
  const acquired = growth.skills.filter((s) => s.status === "acquired").length;
  const tipStyle = { background: c.tip, border: `1px solid ${c.grid}`, borderRadius: 8, color: c.text, fontSize: 12 };

  // Custom dot so each point on the "by skill" line is still colored by status
  // (acquired/in_progress/missing), the way the bars used to be.
  function SkillDot(props) {
    const { cx, cy, payload } = props;
    return <circle cx={cx} cy={cy} r={5} fill={c[payload.status] || c.missing} stroke={c.tip} strokeWidth={1.5} />;
  }

  return (
    <div className="card">
      <div className="growth-head">
        <div>
          <h2>Your growth</h2>
          <p className="sub" style={{ marginTop: 0 }}>
            {acquired} of {growth.skills.length} skills for {growth.goal} acquired. Updates as you mark courses complete.
          </p>
        </div>
        <div className="growth-big" aria-label="Overall progress">{Math.round(growth.overall_percent)}%</div>
      </div>

      <div className="chips" role="tablist" aria-label="Growth chart view">
        <button className={"chip" + (view === "skills" ? " on" : "")} role="tab" aria-selected={view === "skills"}
                onClick={() => setView("skills")}>By skill</button>
        <button className={"chip" + (view === "time" ? " on" : "")} role="tab" aria-selected={view === "time"}
                onClick={() => setView("time")}>Over time</button>
      </div>

      <div style={{ width: "100%", height: 280, marginTop: 12 }}>
        <ResponsiveContainer>
          {view === "skills" ? (
            <LineChart data={skillData} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
              <CartesianGrid stroke={c.grid} vertical={false} />
              <XAxis dataKey="skill" stroke={c.text} tick={{ fontSize: 11 }} interval={0}
                     angle={-30} textAnchor="end" height={64} />
              <YAxis stroke={c.text} tick={{ fontSize: 11 }} domain={[0, 100]} unit="%" />
              <Tooltip contentStyle={tipStyle} formatter={(v) => [`${v}%`, "Progress"]} />
              <Line type="monotone" dataKey="progress" stroke={c.accent} strokeWidth={2}
                    dot={<SkillDot />} activeDot={{ r: 7, fill: c.accent }} />
            </LineChart>
          ) : (
            <LineChart data={growth.timeline} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
              <CartesianGrid stroke={c.grid} vertical={false} />
              <XAxis dataKey="label" stroke={c.text} tick={{ fontSize: 11 }} />
              <YAxis stroke={c.text} tick={{ fontSize: 11 }} allowDecimals={false} />
              <Tooltip contentStyle={tipStyle} formatter={(v) => [v, "Courses completed"]}
                       labelFormatter={(l) => `Week of ${l}`} />
              <Line type="monotone" dataKey="completed" stroke={c.accent} strokeWidth={2}
                    dot={{ r: 4, fill: c.accent }} activeDot={{ r: 7, fill: c.accent }} />
            </LineChart>
          )}
        </ResponsiveContainer>
      </div>

      {view === "skills" ? (
        <div className="growth-legend">
          <span><i style={{ background: c.acquired }} />Acquired</span>
          <span><i style={{ background: c.in_progress }} />In progress</span>
          <span><i style={{ background: c.missing }} />Not started</span>
        </div>
      ) : (
        <p className="note" style={{ marginBottom: 0 }}>Courses completed per week, last 8 weeks.</p>
      )}
    </div>
  );
}
