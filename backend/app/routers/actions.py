from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from .. import actions as actions_mod
from .. import ssh
from ..db import get_engine, get_session
from ..models import ActionLog, Device, utcnow
from .devices import get_device_or_404

router = APIRouter(prefix="/api", tags=["actions"])


class ActionRequest(BaseModel):
    arg: Optional[str] = None


@router.get("/actions")
def list_available_actions():
    return [
        {"id": a.id, "label": a.label, "needs_arg": a.needs_arg, "dangerous": a.dangerous}
        for a in actions_mod.ACTIONS.values()
    ]


def _execute(log_id: int) -> None:
    """Runs in a worker thread with its own DB session."""
    from sqlmodel import Session as S

    with S(get_engine()) as session:
        log = session.get(ActionLog, log_id)
        device = session.get(Device, log.device_id)
        action = actions_mod.get_action(log.action)
        config_error = False
        try:
            command = actions_mod.build_command(log.action, log.arg)
            code, output = ssh.run_ssh(device, command)
        except (ssh.SSHConfigError, actions_mod.ActionError) as exc:
            code, output, config_error = 1, str(exc), True
        except Exception as exc:  # never leave a log stuck in "running"
            code, output = 1, f"Unexpected error: {exc}"

        ok = code == 0 or (action.expects_disconnect and code == 255)
        log.exit_code = code
        log.output = output[-20000:]
        log.status = "success" if ok else "failed"
        log.finished_at = utcnow()
        if config_error:
            pass  # a setup problem says nothing about whether the Pi is up
        elif log.action == "status":
            device.status = "online" if ok else "offline"
        elif action.id in ("reboot", "shutdown") and ok:
            device.status = "offline"
        session.add(log)
        session.add(device)
        session.commit()


@router.post("/devices/{device_id}/actions/{action_id}", response_model=ActionLog, status_code=202)
def run_action(
    device_id: int,
    action_id: str,
    body: ActionRequest,
    background: BackgroundTasks,
    session: Session = Depends(get_session),
):
    device = get_device_or_404(session, device_id)
    try:
        action = actions_mod.get_action(action_id)
        actions_mod.build_command(action_id, body.arg)  # validate input up front
    except actions_mod.ActionError as exc:
        raise HTTPException(422, str(exc))

    running = session.exec(
        select(ActionLog).where(ActionLog.device_id == device.id, ActionLog.status == "running")
    ).first()
    if running:
        raise HTTPException(409, "Another action is still running on this device")

    log = ActionLog(device_id=device.id, action=action.id, arg=body.arg if action.needs_arg else None)
    session.add(log)
    session.commit()
    session.refresh(log)
    background.add_task(_execute, log.id)
    return log


@router.get("/actions/{log_id}", response_model=ActionLog)
def get_action_log(log_id: int, session: Session = Depends(get_session)):
    log = session.get(ActionLog, log_id)
    if not log:
        raise HTTPException(404, "Action not found")
    return log


@router.get("/devices/{device_id}/actions", response_model=List[ActionLog])
def device_history(device_id: int, session: Session = Depends(get_session)):
    get_device_or_404(session, device_id)
    return session.exec(
        select(ActionLog)
        .where(ActionLog.device_id == device_id)
        .order_by(ActionLog.id.desc())
        .limit(50)
    ).all()
