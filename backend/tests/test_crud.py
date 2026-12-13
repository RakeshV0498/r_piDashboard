def mk_device(client, **kw):
    body = {"name": "pi4-media", "model": "Pi 4", "ip_address": "192.168.1.10"}
    body.update(kw)
    r = client.post("/api/devices", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_device_crud(client):
    d = mk_device(client)
    assert d["id"] and d["app_count"] == 0
    assert client.get(f"/api/devices/{d['id']}").json()["name"] == "pi4-media"
    r = client.put(f"/api/devices/{d['id']}", json={"name": "renamed", "model": "Pi 5"})
    assert r.json()["name"] == "renamed" and r.json()["model"] == "Pi 5"
    assert len(client.get("/api/devices").json()) == 1
    assert client.delete(f"/api/devices/{d['id']}").status_code == 204
    assert client.get(f"/api/devices/{d['id']}").status_code == 404


def test_empty_name_rejected(client):
    assert client.post("/api/devices", json={"name": ""}).status_code == 422


def test_apps_storage_and_summary(client):
    d = mk_device(client)
    did = d["id"]
    a = client.post(f"/api/devices/{did}/apps", json={"name": "Pi-hole", "port": 80}).json()
    client.post(f"/api/devices/{did}/storage", json={"label": "SSD", "type": "USB SSD", "capacity_gb": 500, "used_gb": 120})
    client.post(f"/api/devices/{did}/storage", json={"label": "SD", "capacity_gb": 32, "used_gb": 8})
    dev = client.get(f"/api/devices/{did}").json()
    assert dev["app_count"] == 1 and dev["storage_total_gb"] == 532 and dev["storage_used_gb"] == 128
    s = client.get("/api/summary").json()
    assert s["devices"] == 1 and s["apps"] == 1 and s["storage_total_gb"] == 532
    assert client.put(f"/api/apps/{a['id']}", json={"name": "Pi-hole", "version": "6"}).json()["version"] == "6"
    assert client.delete(f"/api/apps/{a['id']}").status_code == 204
    assert client.get(f"/api/devices/{did}/apps").json() == []


def test_storage_used_cannot_exceed_capacity(client):
    d = mk_device(client)
    r = client.post(f"/api/devices/{d['id']}/storage", json={"label": "x", "capacity_gb": 10, "used_gb": 20})
    assert r.status_code == 422


def test_cascade_delete(client):
    d = mk_device(client)
    did = d["id"]
    app_id = client.post(f"/api/devices/{did}/apps", json={"name": "x"}).json()["id"]
    st_id = client.post(f"/api/devices/{did}/storage", json={"label": "x", "capacity_gb": 1}).json()["id"]
    client.delete(f"/api/devices/{did}")
    assert client.delete(f"/api/apps/{app_id}").status_code == 404
    assert client.delete(f"/api/storage/{st_id}").status_code == 404


def test_ssh_key_ref_must_not_be_a_path(client):
    r = client.post("/api/devices", json={"name": "x", "ssh_key_ref": "../../etc/passwd"})
    assert r.status_code == 422


def test_auth_required(anon_client):
    assert anon_client.get("/api/devices").status_code == 401
    assert anon_client.get("/api/summary").status_code == 401
    assert anon_client.post("/api/devices/1/actions/reboot", json={}).status_code == 401
    assert anon_client.post("/api/auth/login", json={"password": "nope"}).status_code == 401
    assert anon_client.post("/api/auth/login", json={"password": "test-pass"}).status_code == 200
    assert anon_client.get("/api/devices").status_code == 200
