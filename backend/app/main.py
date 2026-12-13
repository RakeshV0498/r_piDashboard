from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, func, select

from . import auth, config
from .db import get_session, init_db
from .models import ActionLog, App, Device, Storage
from .routers import actions, devices, items


@asynccontextmanager
async def lifespan(_: FastAPI):
    config.password()  # fail fast if the admin password is not configured
    init_db()
    # a restart mid-action leaves rows stuck in "running"; close them out
    from sqlmodel import Session as S
    from .db import get_engine
    from .models import utcnow

    with S(get_engine()) as s:
        for log in s.exec(select(ActionLog).where(ActionLog.status == "running")).all():
            log.status = "failed"
            log.output += "\n[interrupted by dashboard restart]"
            log.finished_at = utcnow()
            s.add(log)
        s.commit()
    yield


app = FastAPI(title="Pi Dashboard", lifespan=lifespan)

app.include_router(auth.router)
protected = [Depends(auth.require_user)]
app.include_router(devices.router, dependencies=protected)
app.include_router(items.router, dependencies=protected)
app.include_router(actions.router, dependencies=protected)


@app.get("/api/summary", dependencies=protected)
def summary(session: Session = Depends(get_session)):
    total, used = session.exec(
        select(func.coalesce(func.sum(Storage.capacity_gb), 0), func.coalesce(func.sum(Storage.used_gb), 0))
    ).one()
    statuses = dict(session.exec(select(Device.status, func.count()).group_by(Device.status)).all())
    return {
        "devices": session.exec(select(func.count()).select_from(Device)).one(),
        "online": statuses.get("online", 0),
        "apps": session.exec(select(func.count()).select_from(App)).one(),
        "storage_total_gb": total,
        "storage_used_gb": used,
    }


@app.get("/api/health")
def health():
    return {"ok": True}


# Serve the built React app (production image).
if config.STATIC_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=config.STATIC_DIR / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "Not found")
        candidate = (config.STATIC_DIR / path).resolve()
        if path and candidate.is_file() and config.STATIC_DIR.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(config.STATIC_DIR / "index.html")
