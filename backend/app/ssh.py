"""Run a command on a Pi using the system `ssh` binary (no Python crypto deps,
so the image builds on 32-bit Pis too)."""
import re
import subprocess
from typing import Tuple

from . import config
from .models import Device

KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.:_-]*$")
USER_RE = re.compile(r"^[a-z_][a-z0-9_-]*$")


class SSHConfigError(ValueError):
    pass


def build_ssh_args(device: Device, command: str) -> list[str]:
    host = device.ip_address or device.hostname
    if not host or not HOST_RE.match(host):
        raise SSHConfigError("Device needs a valid IP address or hostname")
    if not device.ssh_user or not USER_RE.match(device.ssh_user):
        raise SSHConfigError("Device needs a valid SSH user")
    if not device.ssh_key_ref or not KEY_RE.match(device.ssh_key_ref):
        raise SSHConfigError("Device needs an SSH key file name (no paths)")
    key = config.KEYS_DIR / device.ssh_key_ref
    if not key.is_file():
        raise SSHConfigError(f"Key file not found in keys directory: {device.ssh_key_ref}")
    known_hosts = config.DATA_DIR / "known_hosts"
    return [
        "ssh",
        "-i", str(key),
        "-p", str(int(device.ssh_port)),
        "-o", "BatchMode=yes",
        "-o", f"ConnectTimeout={config.SSH_CONNECT_TIMEOUT}",
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", f"UserKnownHostsFile={known_hosts}",
        "-o", "IdentitiesOnly=yes",
        f"{device.ssh_user}@{host}",
        command,
    ]


def run_ssh(device: Device, command: str) -> Tuple[int, str]:
    """Returns (exit_code, combined output). Never raises for remote failures."""
    args = build_ssh_args(device, command)
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=config.SSH_COMMAND_TIMEOUT,
        )
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        return 124, out + "\n[timed out]"
    except FileNotFoundError:
        return 127, "ssh client not installed"
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
