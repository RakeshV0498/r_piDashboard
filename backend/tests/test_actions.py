import pytest

from app import actions, ssh
from app.models import Device


def test_whitelist_commands():
    assert actions.build_command("reboot", None) == "sudo reboot"
    assert "apt-get -y upgrade" in actions.build_command("update", None)
    assert actions.build_command("restart_service", "nginx") == "sudo systemctl restart nginx"
    assert actions.build_command("restart_container", "pihole") == "docker restart pihole"


@pytest.mark.parametrize("bad", [None, "", "a b", "a;rm -rf /", "$(id)", "x`id`", "-rf", "a&&b", "a\nb", "x" * 65])
def test_arg_validation(bad):
    with pytest.raises(actions.ActionError):
        actions.build_command("restart_service", bad)
    with pytest.raises(actions.ActionError):
        actions.build_command("restart_container", bad)


def test_unknown_action():
    with pytest.raises(actions.ActionError):
        actions.get_action("rm_rf")


def test_ssh_args_validation(tmp_path, monkeypatch):
    from app import config

    monkeypatch.setattr(config, "KEYS_DIR", tmp_path)
    (tmp_path / "k").write_text("x")
    d = Device(name="a", ip_address="10.0.0.5", ssh_user="pi", ssh_key_ref="k")
    args = ssh.build_ssh_args(d, "uptime")
    assert args[0] == "ssh" and args[-2] == "pi@10.0.0.5" and args[-1] == "uptime"
    for field, val in [("ip_address", "-oProxyCommand=x"), ("ssh_user", "pi;x"), ("ssh_key_ref", "../k")]:
        bad = Device(name="a", ip_address="10.0.0.5", ssh_user="pi", ssh_key_ref="k")
        setattr(bad, field, val)
        with pytest.raises(ssh.SSHConfigError):
            ssh.build_ssh_args(bad, "uptime")
    missing = Device(name="a", ip_address="10.0.0.5", ssh_user="pi", ssh_key_ref="nokey")
    with pytest.raises(ssh.SSHConfigError):
        ssh.build_ssh_args(missing, "uptime")


def _device(client):
    return client.post("/api/devices", json={"name": "p", "ip_address": "10.0.0.5", "ssh_user": "pi", "ssh_key_ref": "k"}).json()


def test_run_action_success_and_status(client, monkeypatch):
    calls = []
    monkeypatch.setattr(ssh, "run_ssh", lambda dev, cmd: (calls.append(cmd) or (0, "up 2 hours")))
    d = _device(client)
    r = client.post(f"/api/devices/{d['id']}/actions/status", json={})
    assert r.status_code == 202
    log = client.get(f"/api/actions/{r.json()['id']}").json()  # background task already ran in TestClient
    assert log["status"] == "success" and log["output"] == "up 2 hours"
    assert client.get(f"/api/devices/{d['id']}").json()["status"] == "online"
    assert len(client.get(f"/api/devices/{d['id']}/actions").json()) == 1


def test_failed_status_marks_offline(client, monkeypatch):
    monkeypatch.setattr(ssh, "run_ssh", lambda dev, cmd: (255, "no route to host"))
    d = _device(client)
    r = client.post(f"/api/devices/{d['id']}/actions/status", json={})
    assert client.get(f"/api/actions/{r.json()['id']}").json()["status"] == "failed"
    assert client.get(f"/api/devices/{d['id']}").json()["status"] == "offline"


def test_reboot_disconnect_counts_as_success(client, monkeypatch):
    monkeypatch.setattr(ssh, "run_ssh", lambda dev, cmd: (255, "Connection closed"))
    d = _device(client)
    r = client.post(f"/api/devices/{d['id']}/actions/reboot", json={})
    assert client.get(f"/api/actions/{r.json()['id']}").json()["status"] == "success"


def test_invalid_input_rejected(client, monkeypatch):
    monkeypatch.setattr(ssh, "run_ssh", lambda dev, cmd: (0, ""))
    d = _device(client)
    assert client.post(f"/api/devices/{d['id']}/actions/restart_service", json={"arg": "x; reboot"}).status_code == 422
    assert client.post(f"/api/devices/{d['id']}/actions/nope", json={}).status_code == 422
    assert client.post("/api/devices/999/actions/status", json={}).status_code == 404


def test_missing_ssh_config_reports_failure(client):
    d = client.post("/api/devices", json={"name": "bare"}).json()
    r = client.post(f"/api/devices/{d['id']}/actions/status", json={})
    log = client.get(f"/api/actions/{r.json()['id']}").json()
    assert log["status"] == "failed" and "Device needs" in log["output"]


def test_config_error_does_not_change_status(client):
    d = client.post("/api/devices", json={"name": "bare", "status": "online"}).json()
    client.post(f"/api/devices/{d['id']}/actions/status", json={})
    assert client.get(f"/api/devices/{d['id']}").json()["status"] == "online"
