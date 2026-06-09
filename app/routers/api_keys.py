from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import generate_api_key
from app.deps import get_current_user, get_db
from app.schemas.admin import ApiKeyCreateRequest, ApiKeyCreateResponse, ApiKeyOut
from database.models import ApiKey, User

router = APIRouter(prefix="/api/keys", tags=["api-keys"])


@router.get("", response_model=list[ApiKeyOut])
def my_keys(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(ApiKey)
        .filter(ApiKey.user_id == user.id)
        .order_by(ApiKey.id.desc())
        .all()
    )
    return [
        ApiKeyOut(
            id=k.id,
            name=k.name,
            key_prefix=k.key_prefix,
            scopes=k.scopes,
            is_active=k.is_active,
            user_id=k.user_id,
            username=user.username,
            last_used_at=k.last_used_at,
            created_at=k.created_at,
        )
        for k in rows
    ]


@router.post("", response_model=ApiKeyCreateResponse)
def create_key(
    body: ApiKeyCreateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    full_key, prefix, key_hash = generate_api_key()
    row = ApiKey(
        user_id=user.id,
        name=body.name,
        key_prefix=prefix,
        key_hash=key_hash,
        scopes=body.scopes,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return ApiKeyCreateResponse(
        id=row.id,
        name=row.name,
        key=full_key,
        key_prefix=prefix,
        scopes=row.scopes,
    )


@router.delete("/{key_id}")
def revoke_key(
    key_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    row = (
        db.query(ApiKey)
        .filter(ApiKey.id == key_id, ApiKey.user_id == user.id)
        .first()
    )
    if not row:
        raise HTTPException(404, detail="Ключ не найден")
    row.is_active = False
    db.commit()
    return {"ok": True}
