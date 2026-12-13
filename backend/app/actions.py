"""Whitelisted remote actions. There is deliberately no free-form shell."""
import re
from dataclasses import dataclass
from typing import Callable, Optional

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.@-]{0,63}$")


class ActionError(ValueError):
    pass


@dataclass(frozen=True)
class Action:
    id: str
    label: str
    build: Callable[[Optional[str]], str]
    needs_arg: bool = False
    dangerous: bool = False
    # reboot/shutdown drop the SSH connection, which shows up as exit code 255
    expects_disconnect: bool = False


def _safe_name(arg: Optional[str]) -> str:
    if not arg or not NAME_RE.match(arg):
        raise ActionError("Invalid name (letters, digits, _ . @ - only, max 64 chars)")
    return arg


STATUS_CMD = (
    "echo '## uptime'; uptime -p; "
    "echo '## disk'; df -h /; "
    "echo '## temperature'; "
    "(vcgencmd measure_temp 2>/dev/null || "
    "awk '{printf \"%.1f C\\n\", $1/1000}' /sys/class/thermal/thermal_zone0/temp); "
    "echo '## memory'; free -m"
)

ACTIONS: dict[str, Action] = {
    a.id: a
    for a in [
        Action("status", "Check status", lambda _: STATUS_CMD),
        Action(
            "update",
            "Update packages",
            lambda _: "sudo apt-get update && sudo apt-get -y upgrade",
            dangerous=True,
        ),
        Action("reboot", "Reboot", lambda _: "sudo reboot", dangerous=True, expects_disconnect=True),
        Action(
            "shutdown",
            "Shut down",
            lambda _: "sudo shutdown -h now",
            dangerous=True,
            expects_disconnect=True,
        ),
        Action(
            "restart_service",
            "Restart systemd service",
            lambda arg: f"sudo systemctl restart {_safe_name(arg)}",
            needs_arg=True,
        ),
        Action(
            "restart_container",
            "Restart Docker container",
            lambda arg: f"docker restart {_safe_name(arg)}",
            needs_arg=True,
        ),
    ]
}


def get_action(action_id: str) -> Action:
    try:
        return ACTIONS[action_id]
    except KeyError:
        raise ActionError(f"Unknown action '{action_id}'")


def build_command(action_id: str, arg: Optional[str]) -> str:
    action = get_action(action_id)
    if action.needs_arg:
        return action.build(arg)
    return action.build(None)
