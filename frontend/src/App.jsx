import { useEffect, useState } from "react";
import { Link, Route, Routes } from "react-router-dom";
import { api } from "./api";
import Login from "./pages/Login.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import DeviceDetail from "./pages/DeviceDetail.jsx";

export default function App() {
  const [authed, setAuthed] = useState(null); // null = checking

  useEffect(() => {
    api.me().then(() => setAuthed(true)).catch(() => setAuthed(false));
  }, []);

  if (authed === null) return <p className="muted center">Loading…</p>;
  if (!authed) return <Login onLogin={() => setAuthed(true)} />;

  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">🥧 Pi Dashboard</Link>
        <button className="link" onClick={() => api.logout().then(() => setAuthed(false))}>
          Log out
        </button>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/devices/:id" element={<DeviceDetail />} />
          <Route path="*" element={<p>Page not found.</p>} />
        </Routes>
      </main>
    </>
  );
}
