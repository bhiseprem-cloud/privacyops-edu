import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session
from .db import get_db
from .models import User

SECRET = os.getenv("APP_SECRET", "local-development-only-secret-change-me")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
ROLES = {"administrator", "privacy_officer", "records_officer", "reviewer", "data_principal"}


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return base64.urlsafe_b64encode(salt + digest).decode()


def verify_password(password: str, encoded: str) -> bool:
    try:
        raw = base64.urlsafe_b64decode(encoded.encode())
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), raw[:16], 310_000)
        return hmac.compare_digest(raw[16:], digest)
    except Exception:
        return False


def _token(user: User) -> str:
    payload = (
        base64.urlsafe_b64encode(
            json.dumps({"uid": user.id, "exp": int(time.time()) + 8 * 3600}).encode()
        )
        .decode()
        .rstrip("=")
    )
    signature = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return payload + "." + signature


def _user_id(token: str) -> int | None:
    try:
        payload, sig = token.split(".", 1)
        expected = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        return data["uid"] if data["exp"] > time.time() else None
    except Exception:
        return None


def login_user(response: Response, user: User):
    response.set_cookie(
        "privacyops_session",
        _token(user),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=28800,
        path="/",
    )


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    uid = _user_id(request.cookies.get("privacyops_session", ""))
    user = db.get(User, uid) if uid else None
    if not user or not user.active:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


def require_roles(*roles):
    def dependency(user: User = Depends(current_user)):
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient role")
        return user

    return dependency
