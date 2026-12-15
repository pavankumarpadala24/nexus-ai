from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

from src.auth.tokens import (
    verify_token,
    AuthenticationError,
    AuthenticationConfigurationError
)

from src.auth.rbac import resolve_identity


bearer = HTTPBearer(auto_error=False)


def unauthorized():
    return HTTPException(
        status_code=401,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Bearer"}
    )


def current_user(credentials=Depends(bearer)):

    if credentials is None:
        raise unauthorized()

    try:
        claims = verify_token(
            credentials.credentials
        )

    except AuthenticationError:
        raise unauthorized()

    except AuthenticationConfigurationError:
        raise HTTPException(
            status_code=503,
            detail="Authentication unavailable"
        )

    principal = resolve_identity(
        claims["iss"],
        claims["sub"]
    )

    if principal is None:
        raise unauthorized()

    return principal


def require_admin(principal=Depends(current_user)):

    if principal.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions"
        )

    return principal
