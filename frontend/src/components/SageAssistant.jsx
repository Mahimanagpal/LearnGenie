import { useEffect, useRef, useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";
import { meta, recommendations, skillGap, roadmap, users } from "../services/api.js";
import SageAvatar from "./SageAvatar.jsx";

const GREETING =
  "Hi, I'm Sage! Your personal AI learning companion. Tell me your career goal, and I'll help you " +
  "discover the right courses, build skills, and plan your learning journey.";

const SUGGESTION_CHIPS = ["Set my goal", "Recommend courses", "My skill gap", "Show my roadmap"];

/** A rule-based assistant (no external LLM / API key) that answers by calling
 * this app's own endpoints — setting a career goal, pulling recommendations,
 * summarizing skill gap, and reading back the roadmap. */
export default function SageAssistant() {
  const { token, user, refreshUser } = useAuth();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([{ from: "bot", text: GREETING }]);
  const [input, setInput] = useState("");
  const [goals, setGoals] = useState([]);
  const [busy, setBusy] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    if (token) meta.goals().then((r) => setGoals(r.data)).catch(() => {});
  }, [token]);

  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [messages, open]);

  if (!token) return null;

  function say(text) {
    setMessages((m) => [...m, { from: "bot", text }]);
  }

  async function setGoalTo(goalName) {
    await users.update({ career_goal: goalName });
    await refreshUser();
    say(`Done — I've set your career goal to "${goalName}". Want a few course recommendations now, or should I check your skill gap?`);
  }

  async function handleMessage(text) {
    const lower = text.toLowerCase();
    const matchedGoal = goals.find((g) => lower.includes(g.name.toLowerCase()));

    if (matchedGoal) {
      await setGoalTo(matchedGoal.name);
      return;
    }
    if (/goal/.test(lower)) {
      say("Here are the goals I can set you up for — just tell me which one:\n" + goals.map((g) => `• ${g.name}`).join("\n"));
      return;
    }
    if (/recommend|course|suggest/.test(lower)) {
      try {
        const { data } = await recommendations.get({ top_n: 3 });
        say(data.length
          ? "Here are a few picks for you:\n" + data.map((r) => `• ${r.course.title} — ${Math.round(r.score * 100)}% match`).join("\n")
          : "I don't have enough to go on yet — set a career goal and I'll find courses for you.");
      } catch {
        say("Set a career goal first (just tell me which one) and I'll pull some recommendations.");
      }
      return;
    }
    if (/gap|missing|weak/.test(lower)) {
      try {
        const { data } = await skillGap.get();
        const missing = data.items.filter((i) => !i.available).map((i) => i.skill);
        say(missing.length
          ? `You're ${Math.round(data.percent_ready)}% ready for ${data.goal}. Still missing: ${missing.join(", ")}.`
          : `You're fully covered for ${data.goal} — no gaps! 🎉`);
      } catch {
        say("Set a career goal first and I can tell you exactly what's missing.");
      }
      return;
    }
    if (/roadmap|plan|path/.test(lower)) {
      try {
        const { data } = await roadmap.get();
        say(`Your roadmap for ${data.goal}:\n` + data.phases.map((p) => `${p.phase}. ${p.skill} — ${p.status.replace("_", " ")}`).join("\n"));
      } catch {
        say("Set a career goal first and I'll put together your roadmap.");
      }
      return;
    }
    if (!user?.career_goal) {
      say("I can help once I know your goal. Try one of: " + goals.map((g) => g.name).join(", "));
      return;
    }
    say("I can set a career goal, recommend courses, explain your skill gap, or walk through your roadmap — just ask, or tap a suggestion below.");
  }

  async function handleSend(e) {
    e.preventDefault();
    const text = input.trim();
    if (!text || busy) return;
    setMessages((m) => [...m, { from: "user", text }]);
    setInput("");
    setBusy(true);
    try {
      await handleMessage(text);
    } finally {
      setBusy(false);
    }
  }

  function handleChip(text) {
    if (busy) return;
    setMessages((m) => [...m, { from: "user", text }]);
    setBusy(true);
    handleMessage(text).finally(() => setBusy(false));
  }

  return (
    <>
      <button className="sage-fab" onClick={() => setOpen((o) => !o)} aria-label="Open Sage assistant">
        {open ? <span style={{ fontSize: 20 }}>✕</span> : <SageAvatar size={44} />}
      </button>
      {open && (
        <div className="sage-panel">
          <div className="sage-head">
            <SageAvatar size={36} />
            <div>
              <div className="sage-name">Sage</div>
              <div className="sage-sub">AI learning companion</div>
            </div>
          </div>
          <div className="sage-messages" ref={scrollRef}>
            {messages.map((m, i) => (
              <div key={i} className={`sage-msg ${m.from}`}>{m.text}</div>
            ))}
            {busy && <div className="sage-msg bot sage-typing">Thinking…</div>}
          </div>
          <div className="sage-chips">
            {SUGGESTION_CHIPS.map((s) => (
              <button key={s} className="sage-chip" onClick={() => handleChip(s)} disabled={busy}>{s}</button>
            ))}
          </div>
          <form className="sage-input-row" onSubmit={handleSend}>
            <input type="text" value={input} onChange={(e) => setInput(e.target.value)}
                   placeholder="Tell me your goal, or ask for courses..." disabled={busy} />
            <button type="submit" disabled={busy || !input.trim()}>Send</button>
          </form>
        </div>
      )}
    </>
  );
}
