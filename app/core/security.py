from fastapi import Header, HTTPException
from app.core.config import settings

def require_admin(x_api_key: str | None = Header(default=None)):
    if x_api_key != settings.admin_api_key:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True
