"""Create the first administrator from environment configuration, without a public route."""

import os
from sqlalchemy import select
from .db import Base, SessionLocal, engine
from .models import AuditEvent, User
from .security import hash_password


def main():
    Base.metadata.create_all(engine)
    email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "admin@example.test").strip().lower()
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
    if len(password) < 14 or password == "ChangeThisLocalOnly123!":
        raise SystemExit("Set a unique BOOTSTRAP_ADMIN_PASSWORD of at least 14 characters")
    with SessionLocal.begin() as db:
        if db.scalar(select(User.id).limit(1)):
            raise SystemExit("Bootstrap refused: a user already exists")
        user = User(
            email=email,
            display_name="Local Administrator",
            password_hash=hash_password(password),
            role="administrator",
        )
        db.add(user)
        db.flush()
        db.add(
            AuditEvent(
                actor=email,
                action="bootstrap",
                object_type="user",
                object_id=str(user.id),
                details={"method": "local-cli"},
            )
        )
    print(f"Created local administrator: {email}")


if __name__ == "__main__":
    main()
