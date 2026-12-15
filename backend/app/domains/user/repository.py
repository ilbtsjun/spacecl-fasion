from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.domains.user.models import RefreshToken, User

def get_by_email(db: Session, email: str) -> User | None:
    stmt = select(User).where(User.email == email, User.deleted_at.is_(None))
    return db.scalar(stmt)

def get_by_id(db: Session, user_id: int, include_deleted: bool = False) -> User | None:
    user = db.get(User, user_id)
    if user is not None and not include_deleted and user.deleted_at is not None:
        return None
    return user

def get_refresh_token(db: Session, token_hash: str) -> RefreshToken | None:
    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
    return db.scalar(stmt)

def revoke_all_refresh(db: Session, user_id: int) -> None:
    stmt = (update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc))
    )
    db.execute(stmt)
