import { useEffect, useRef, useState } from "react";
import { api } from "../api";

export default function ActionsPanel({ device, onDone }) {
  const [actions, setActions] = useState([]);
  const [history, setHistory] = useState([]);
  const [current, setCurrent] = useState(null);
  const [arg, setArg] = useState({ restart_service: "", restart_container: "" });
  const [error, setError] = useState("");
  const timer = useRef(null);

  const loadHistory = () => api.history(device.id).then(setHistory).catch(() => {});

  useEffect(() => {
    api.actionList().then(setActions);
    loadHistory();
    return () => clearTimeout(timer.current);
  }, [device.id]);

  function poll(logId) {
    api.actionLog(logId).then((log) => {
      setCurrent(log);
      if (log.status === "running") timer.current = setTimeout(() => poll(logId), 1500);
      else { loadHistory(); onDone?.(); }
    });
  }

  async function run(a) {
    setError("");
    if (a.dangerous && !window.confirm(`${a.label} on ${device.name}?`)) return;
    try {
      const log = await api.runAction(device.id, a.id, a.needs_arg ? arg[a.id] : null);
      setCurrent(log);
      poll(log.id);
    } catch (e) {
      setError(e.message);
    }
  }

  const busy = current?.status === "running";
  const sshReady = device.ssh_user && device.ssh_key_ref && (device.ip_address || device.hostname);

  return (
    <section className="card">
      <h3>Remote actions</h3>
      {!sshReady && <p className="muted">Set an IP/hostname, SSH user and SSH key file to enable actions (edit the device).</p>}
      <div className="actions">
        {actions.map((a) => (
          <div key={a.id} className="action">
            {a.needs_arg && (
              <input placeholder={a.id === "restart_service" ? "service name" : "container name"}
                value={arg[a.id]} onChange={(e) => setArg({ ...arg, [a.id]: e.target.value })} />
            )}
            <button className={a.dangerous ? "danger" : ""} disabled={!sshReady || busy} onClick={() => run(a)}>
              {a.label}
            </button>
          </div>
        ))}
      </div>
      {error && <p className="error">{error}</p>}
      {current && (
        <>
          <p><b>{current.action}</b> <span className={`badge ${current.status}`}>{current.status}</span></p>
          <pre className="output">{current.output || (busy ? "Running…" : "(no output)")}</pre>
        </>
      )}
      {history.length > 0 && (
        <details>
          <summary>History ({history.length})</summary>
          <table>
            <thead><tr><th>When</th><th>Action</th><th>Result</th><th></th></tr></thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.id}>
                  <td>{new Date(h.started_at + (h.started_at.endsWith("Z") || h.started_at.includes("+") ? "" : "Z")).toLocaleString()}</td>
                  <td>{h.action}{h.arg ? ` ${h.arg}` : ""}</td>
                  <td><span className={`badge ${h.status}`}>{h.status}</span></td>
                  <td><button className="link" onClick={() => setCurrent(h)}>view</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      )}
    </section>
  );
}
