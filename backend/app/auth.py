import hmac

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from itsdangerous import BadSignature, SignatureExpired, TimedSerializer
from pydantic import BaseModel

from . import config

COOKIE = "pidash_session"
router = APIRouter(prefix="/api/auth", tags=["auth"])


def _serializer() -> TimedSerializer:
    return TimedSerializer(config.secret(), salt="pidash-session")


def require_user(session: str | None = Cookie(default=None, alias=COOKIE)) -> str:
    if not session:
        raise HTTPException(401, "Not authenticated")
    try:
        data = _serializer().loads(session, max_age=config.SESSION_MAX_AGE)
    except (BadSignature, SignatureExpired):
        raise HTTPException(401, "Session expired")
    return data["user"]


class Login(BaseModel):
    password: str


@router.post("/login")
def login(body: Login, response: Response):
    if not hmac.compare_digest(body.password.encode(), config.password().encode()):
        raise HTTPException(401, "Wrong password")
    token = _serializer().dumps({"user": "admin"})
    response.set_cookie(
        COOKIE, token, httponly=True, samesite="strict", max_age=config.SESSION_MAX_AGE
    )
    return {"ok": True}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE)
    return {"ok": True}


@router.get("/me")
def me(user: str = Depends(require_user)):
    return {"user": user}
