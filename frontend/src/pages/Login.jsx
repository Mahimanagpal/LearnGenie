import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { auth, users } from "../services/api.js";
import { useAuth } from "../context/AuthContext.jsx";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [mode, setMode] = useState("login");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "login") {
        const { data } = await auth.login({ email, password });
        await login(data.access_token);
        // New/returning users without a career goal yet go through onboarding first.
        try {
          const { data: me } = await users.me();
          navigate(me.career_goal ? "/" : "/onboarding");
        } catch {
          navigate("/");
        }
      } else {
        await auth.register({ name, email, password });
        setMode("login");
        setError("");
      }
    } catch (err) {
      setError(err?.response?.data?.detail || "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="wrap" style={{ maxWidth: 420 }}>
      <div className="card">
        <h2>{mode === "login" ? "Log in" : "Create your account"}</h2>
        <form onSubmit={handleSubmit}>
          {mode === "register" && (
            <>
              <label>Name</label>
              <input type="text" value={name} onChange={(e) => setName(e.target.value)} required />
            </>
          )}
          <label>Email</label>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <label>Password</label>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          {error && <div className="error-box">{error}</div>}
          <button className="primary" type="submit" disabled={busy}>
            {mode === "login" ? "Log in" : "Register"}
          </button>
        </form>
        <div style={{ marginTop: 12 }}>
          <button className="ghost small" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>
            {mode === "login" ? "Need an account? Register" : "Have an account? Log in"}
          </button>
        </div>
      </div>
    </div>
  );
}
