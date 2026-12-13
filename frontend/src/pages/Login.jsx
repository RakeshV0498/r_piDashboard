import { useState } from "react";
import { api } from "../api";

export default function Login({ onLogin }) {
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    try {
      await api.login(password);
      onLogin();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form className="card login" onSubmit={submit}>
      <h1>🥧 Pi Dashboard</h1>
      <input type="password" autoFocus placeholder="Password" value={password}
        onChange={(e) => setPassword(e.target.value)} />
      <button type="submit">Log in</button>
      {error && <p className="error">{error}</p>}
    </form>
  );
}
