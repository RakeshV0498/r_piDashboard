export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

async function request(method, url, body) {
  const res = await fetch(url, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
    credentials: "same-origin",
  });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    let msg = data.detail || res.statusText;
    if (Array.isArray(msg)) msg = msg.map((e) => `${e.loc?.slice(-1)[0]}: ${e.msg}`).join(", ");
    throw new ApiError(res.status, msg);
  }
  return data;
}

export const api = {
  login: (password) => request("POST", "/api/auth/login", { password }),
  logout: () => request("POST", "/api/auth/logout"),
  me: () => request("GET", "/api/auth/me"),
  summary: () => request("GET", "/api/summary"),
  devices: () => request("GET", "/api/devices"),
  device: (id) => request("GET", `/api/devices/${id}`),
  createDevice: (d) => request("POST", "/api/devices", d),
  updateDevice: (id, d) => request("PUT", `/api/devices/${id}`, d),
  deleteDevice: (id) => request("DELETE", `/api/devices/${id}`),
  apps: (id) => request("GET", `/api/devices/${id}/apps`),
  createApp: (id, a) => request("POST", `/api/devices/${id}/apps`, a),
  updateApp: (id, a) => request("PUT", `/api/apps/${id}`, a),
  deleteApp: (id) => request("DELETE", `/api/apps/${id}`),
  storage: (id) => request("GET", `/api/devices/${id}/storage`),
  createStorage: (id, s) => request("POST", `/api/devices/${id}/storage`, s),
  updateStorage: (id, s) => request("PUT", `/api/storage/${id}`, s),
  deleteStorage: (id) => request("DELETE", `/api/storage/${id}`),
  actionList: () => request("GET", "/api/actions"),
  runAction: (id, action, arg) => request("POST", `/api/devices/${id}/actions/${action}`, { arg }),
  actionLog: (logId) => request("GET", `/api/actions/${logId}`),
  history: (id) => request("GET", `/api/devices/${id}/actions`),
};
