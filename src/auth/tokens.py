import os
from pathlib import Path

import jwt


class AuthenticationError(Exception):
    pass


class AuthenticationConfigurationError(Exception):
    pass


def verify_token(token: str) -> dict:

    issuer = os.getenv("JWT_ISSUER")
    audience = os.getenv("JWT_AUDIENCE")
    key_path = os.getenv("JWT_PUBLIC_KEY_FILE")

    if not all((issuer, audience, key_path)):
        raise AuthenticationConfigurationError(
            "JWT verification is not configured"
        )

    try:
        public_key = Path(key_path).read_bytes()

    except OSError as exc:
        raise AuthenticationConfigurationError(
            "JWT public key unavailable"
        ) from exc

    try:
        claims = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=audience,
            options={
                "require": [
                    "exp",
                    "iat",
                    "iss",
                    "aud",
                    "sub"
                ]
            }
        )

        header = jwt.get_unverified_header(token)

        if header.get("typ") != "at+jwt":
            raise AuthenticationError(
                "Expected an access token"
            )

        if not isinstance(claims["sub"], str):
            raise AuthenticationError(
                "Invalid token subject"
            )

        return claims

    except jwt.InvalidTokenError as exc:
        raise AuthenticationError(
            "Invalid or expired access token"
        ) from exc

    except jwt.InvalidKeyError as exc:
        raise AuthenticationConfigurationError(
            "Invalid verification key"
        ) from exc
