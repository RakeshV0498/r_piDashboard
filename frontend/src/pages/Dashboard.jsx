import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import Modal from "../components/Modal.jsx";
import StorageBar, { fmtGb } from "../components/StorageBar.jsx";
import FormFields, { DEVICE_FIELDS } from "../components/FormFields.jsx";

export default function Dashboard() {
  const [devices, setDevices] = useState(null);
  const [summary, setSummary] = useState(null);
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState("");

  const load = () =>
    Promise.all([api.devices(), api.summary()])
      .then(([d, s]) => { setDevices(d); setSummary(s); })
      .catch((e) => setError(e.message));

  useEffect(() => { load(); }, []);

  return (
    <>
      {error && <p className="error">{error}</p>}
      {summary && (
        <section className="stats">
          <div className="card"><b>{summary.devices}</b><span>Pis</span></div>
          <div className="card"><b>{summary.online}</b><span>Online</span></div>
          <div className="card"><b>{summary.apps}</b><span>Apps</span></div>
          <div className="card"><b>{fmtGb(summary.storage_used_gb)}</b><span>of {fmtGb(summary.storage_total_gb)} used</span></div>
        </section>
      )}
      <div className="row between">
        <h2>Devices</h2>
        <button onClick={() => setAdding(true)}>+ Add Pi</button>
      </div>
      {devices && devices.length === 0 && <p className="muted">No Pis yet. Add your first one.</p>}
      <section className="grid">
        {devices?.map((d) => (
          <Link key={d.id} to={`/devices/${d.id}`} className="card device">
            <div className="row between">
              <h3>{d.name}</h3>
              <span className={`badge ${d.status}`}>{d.status}</span>
            </div>
            <p className="muted">{d.model}{d.ip_address ? ` · ${d.ip_address}` : ""}</p>
            {d.role && <p>{d.role}</p>}
            <p className="muted">{d.app_count} app{d.app_count === 1 ? "" : "s"}</p>
            <StorageBar used={d.storage_used_gb} total={d.storage_total_gb} />
          </Link>
        ))}
      </section>
      {adding && (
        <Modal title="Add Pi" onClose={() => setAdding(false)}>
          <FormFields fields={DEVICE_FIELDS} onCancel={() => setAdding(false)}
            onSubmit={async (v) => { await api.createDevice(v); setAdding(false); load(); }} />
        </Modal>
      )}
    </>
  );
}
