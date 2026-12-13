import { useState } from "react";

// Generic form driven by a field list: {key, label, type, options, required}
export default function FormFields({ fields, initial, onSubmit, onCancel, submitLabel = "Save" }) {
  const [values, setValues] = useState(() => {
    const v = {};
    fields.forEach((f) => (v[f.key] = initial?.[f.key] ?? f.default ?? (f.options ? f.options[0] : "")));
    return v;
  });
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    const out = {};
    fields.forEach((f) => {
      let val = values[f.key];
      if (f.type === "number") val = val === "" ? (f.nullable === false ? 0 : null) : Number(val);
      else if (val === "" && !f.required) val = null;
      out[f.key] = val;
    });
    try {
      await onSubmit(out);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form onSubmit={submit} className="form">
      {fields.map((f) => (
        <label key={f.key} className={f.wide ? "wide" : ""}>
          {f.label}
          {f.options ? (
            <select value={values[f.key]} onChange={(e) => setValues({ ...values, [f.key]: e.target.value })}>
              {f.options.map((o) => <option key={o}>{o}</option>)}
            </select>
          ) : f.type === "textarea" ? (
            <textarea rows={3} value={values[f.key]} onChange={(e) => setValues({ ...values, [f.key]: e.target.value })} />
          ) : (
            <input type={f.type || "text"} step={f.type === "number" ? "any" : undefined}
              required={f.required} value={values[f.key]}
              onChange={(e) => setValues({ ...values, [f.key]: e.target.value })} />
          )}
        </label>
      ))}
      {error && <p className="error wide">{error}</p>}
      <div className="row wide">
        <button type="submit">{submitLabel}</button>
        <button type="button" className="secondary" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

export const PI_MODELS = ["Pi Zero W", "Pi Zero 2 W", "Pi 3B", "Pi 3B+", "Pi 4", "Pi 400", "Pi 5", "Other"];
export const STATUSES = ["unknown", "online", "offline"];

export const DEVICE_FIELDS = [
  { key: "name", label: "Name", required: true },
  { key: "model", label: "Model", options: PI_MODELS, default: "Pi 4" },
  { key: "ip_address", label: "IP address" },
  { key: "hostname", label: "Hostname" },
  { key: "mac", label: "MAC address" },
  { key: "ram_gb", label: "RAM (GB)", type: "number" },
  { key: "os", label: "OS" },
  { key: "os_version", label: "OS version" },
  { key: "location", label: "Location" },
  { key: "role", label: "Role" },
  { key: "status", label: "Status", options: STATUSES },
  { key: "ssh_user", label: "SSH user" },
  { key: "ssh_port", label: "SSH port", type: "number", default: 22, nullable: false },
  { key: "ssh_key_ref", label: "SSH key file name (in keys folder)" },
  { key: "notes", label: "Notes", type: "textarea", wide: true },
];

export const APP_FIELDS = [
  { key: "name", label: "Name", required: true },
  { key: "type", label: "Type", options: ["docker", "systemd", "manual"], default: "docker" },
  { key: "version", label: "Version" },
  { key: "port", label: "Port", type: "number" },
  { key: "url", label: "URL" },
  { key: "status", label: "Status", options: STATUSES },
  { key: "notes", label: "Notes", type: "textarea", wide: true },
];

export const STORAGE_FIELDS = [
  { key: "label", label: "Label", required: true },
  { key: "type", label: "Type", options: ["SD", "USB SSD", "NVMe", "HDD", "NAS mount"], default: "SD" },
  { key: "capacity_gb", label: "Capacity (GB)", type: "number", required: true, nullable: false },
  { key: "used_gb", label: "Used (GB)", type: "number", nullable: false },
  { key: "mount_point", label: "Mount point" },
  { key: "filesystem", label: "Filesystem" },
  { key: "notes", label: "Notes", type: "textarea", wide: true },
];
