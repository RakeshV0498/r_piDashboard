import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import Modal from "../components/Modal.jsx";
import StorageBar from "../components/StorageBar.jsx";
import ActionsPanel from "../components/ActionsPanel.jsx";
import FormFields, { APP_FIELDS, DEVICE_FIELDS, STORAGE_FIELDS } from "../components/FormFields.jsx";

export default function DeviceDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [device, setDevice] = useState(null);
  const [apps, setApps] = useState([]);
  const [storage, setStorage] = useState([]);
  const [modal, setModal] = useState(null); // {kind, item}
  const [error, setError] = useState("");

  const load = () =>
    Promise.all([api.device(id), api.apps(id), api.storage(id)])
      .then(([d, a, s]) => { setDevice(d); setApps(a); setStorage(s); })
      .catch((e) => setError(e.message));

  useEffect(() => { load(); }, [id]);

  if (error) return <p className="error">{error}</p>;
  if (!device) return <p className="muted">Loading…</p>;

  const close = () => setModal(null);
  const after = async (fn) => { await fn(); close(); load(); };

  async function remove(label, fn) {
    if (window.confirm(`Delete ${label}?`)) { await fn(); load(); }
  }

  const info = [
    ["Model", device.model], ["IP", device.ip_address], ["Hostname", device.hostname],
    ["MAC", device.mac], ["RAM", device.ram_gb && `${device.ram_gb} GB`],
    ["OS", [device.os, device.os_version].filter(Boolean).join(" ")],
    ["Location", device.location], ["Role", device.role],
  ].filter(([, v]) => v);

  return (
    <>
      <div className="row between">
        <h2>{device.name} <span className={`badge ${device.status}`}>{device.status}</span></h2>
        <div className="row">
          <button className="secondary" onClick={() => setModal({ kind: "device" })}>Edit</button>
          <button className="danger" onClick={async () => {
            if (window.confirm(`Delete ${device.name} and all its apps and storage?`)) {
              await api.deleteDevice(device.id); navigate("/");
            }
          }}>Delete</button>
        </div>
      </div>

      <section className="card">
        <dl className="info">
          {info.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
        </dl>
        {device.notes && <p className="muted">{device.notes}</p>}
      </section>

      <ActionsPanel device={device} onDone={load} />

      <section className="card">
        <div className="row between">
          <h3>Apps</h3>
          <button onClick={() => setModal({ kind: "app" })}>+ Add app</button>
        </div>
        {apps.length === 0 ? <p className="muted">No apps recorded.</p> : (
          <table>
            <thead><tr><th>Name</th><th>Type</th><th>Version</th><th>Port</th><th>Status</th><th></th></tr></thead>
            <tbody>
              {apps.map((a) => (
                <tr key={a.id}>
                  <td>{a.url ? <a href={a.url} target="_blank" rel="noreferrer">{a.name}</a> : a.name}</td>
                  <td>{a.type}</td><td>{a.version}</td><td>{a.port}</td>
                  <td><span className={`badge ${a.status}`}>{a.status}</span></td>
                  <td className="row">
                    <button className="link" onClick={() => setModal({ kind: "app", item: a })}>edit</button>
                    <button className="link" onClick={() => remove(a.name, () => api.deleteApp(a.id))}>delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="card">
        <div className="row between">
          <h3>Storage</h3>
          <button onClick={() => setModal({ kind: "storage" })}>+ Add storage</button>
        </div>
        {storage.length === 0 ? <p className="muted">No storage recorded.</p> : (
          <table>
            <thead><tr><th>Label</th><th>Type</th><th>Mount</th><th>FS</th><th style={{ width: "30%" }}>Usage</th><th></th></tr></thead>
            <tbody>
              {storage.map((s) => (
                <tr key={s.id}>
                  <td>{s.label}</td><td>{s.type}</td><td>{s.mount_point}</td><td>{s.filesystem}</td>
                  <td><StorageBar used={s.used_gb} total={s.capacity_gb} /></td>
                  <td className="row">
                    <button className="link" onClick={() => setModal({ kind: "storage", item: s })}>edit</button>
                    <button className="link" onClick={() => remove(s.label, () => api.deleteStorage(s.id))}>delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      {modal?.kind === "device" && (
        <Modal title="Edit Pi" onClose={close}>
          <FormFields fields={DEVICE_FIELDS} initial={device} onCancel={close}
            onSubmit={(v) => after(() => api.updateDevice(device.id, v))} />
        </Modal>
      )}
      {modal?.kind === "app" && (
        <Modal title={modal.item ? "Edit app" : "Add app"} onClose={close}>
          <FormFields fields={APP_FIELDS} initial={modal.item} onCancel={close}
            onSubmit={(v) => after(() => modal.item ? api.updateApp(modal.item.id, v) : api.createApp(device.id, v))} />
        </Modal>
      )}
      {modal?.kind === "storage" && (
        <Modal title={modal.item ? "Edit storage" : "Add storage"} onClose={close}>
          <FormFields fields={STORAGE_FIELDS} initial={modal.item} onCancel={close}
            onSubmit={(v) => after(() => modal.item ? api.updateStorage(modal.item.id, v) : api.createStorage(device.id, v))} />
        </Modal>
      )}
    </>
  );
}
