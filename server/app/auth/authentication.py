import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt

from server.app.auth.email_service import Email, send_verification_email
from server.app.auth.password_service import PasswordService
from server.app.auth.verification_code import generate_verification_code
from server.app.core.config import settings
from server.app.database.cache_service import RedisService
from server.app.database.database_service import (
    LoginUser,
    RefreshTokenService,
    SignupUser,
    UserService,
)
from server.logger import get_logger

logger = get_logger(__name__)


BASE_DIR = Path(__file__).resolve().parent
PRIVATE_KEY = Path(BASE_DIR / "keys/private.pem").read_text()
PUBLIC_KEY = Path(BASE_DIR / "keys/public.pem").read_text()


def signup(user_info: SignupUser) -> bool:
    logger.info(
        "signup started username=%r email=%s", user_info.username, user_info.email
    )

    try:
        password_hash = PasswordService.hash_password(password=user_info.password)
        logger.debug("password hashed for %s", user_info.email)

        user_id = UserService.create_user(
            username=user_info.username,
            email=str(user_info.email),
            password_hash=password_hash,
        )

        logger.info(
            "user registered username=%r email=%s id=%s",
            user_info.username,
            user_info.email,
            user_id,
        )

        return True

    except Exception:
        logger.exception(
            "signup failed for %s",
            user_info.email,
        )
        raise


def login(user_info: LoginUser) -> tuple[bool, dict | None]:
    logger.info(
        "login started email=%s username=%s", user_info.email, user_info.username
    )

    try:
        user = UserService.get_user_data(
            email=user_info.email,
            username=user_info.username,
        )
    except Exception:
        logger.exception("login failed: user lookup error for %s", user_info.email)
        raise

    if user is None:
        PasswordService.verify_password(
            password=user_info.password,
            hashed_pw=settings.DUMMY_HASH,
        )

        logger.warning("login failed: invalid credentials email=%s", user_info.email)
        return False, None

    verify = PasswordService.verify_password(
        password=user_info.password,
        hashed_pw=user.password_hash,
    )

    if not verify:
        logger.warning(
            "login failed for %s: invalid password",
            user_info.email,
        )
        return False, None

    now = datetime.now(timezone.utc)

    logger.info(
        "create refresh-token for user-id: %d on %s",
        user.id,
        user_info.client_type or "",
    )

    refresh_token = secrets.token_urlsafe(32)
    hash_token = hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()

    try:
        access_token = jwt.encode(
            payload={
                "sub": str(user.id),
                "iat": now,
                "exp": now + timedelta(minutes=15),
            },
            key=PRIVATE_KEY,
            algorithm="RS256",
        )
    except Exception:
        logger.exception("access token generation failed user_id=%s", user.id)
        raise

    created = RefreshTokenService.create_refresh_token(
        user_id=user.id,
        client_type=user_info.client_type or "",
        hash_token=hash_token,
        now=now,
    )

    if not created:
        logger.warning("refresh token creation failed user_id=%s", user.id)
        return False, None

    logger.info("login successful for user_id=%s", user.id)

    return True, {"access_token": access_token, "refresh_token": refresh_token}


def logout(refresh_token: str, user_id: int) -> bool:
    hash_token = hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()

    now = datetime.now(timezone.utc)

    return RefreshTokenService.revoke_refresh_token(
        hash_token=hash_token,
        user_id=user_id,
        now=now,
    )


def access_token_validation(access_token: str) -> dict | bool:
    try:
        return jwt.decode(
            jwt=access_token, algorithms="RS256", key=PRIVATE_KEY, verify=True
        )
    except jwt.exceptions.DecodeError:
        return False


def refresh_token_rotation(old_token: str) -> tuple[bool, dict | None]:

    new_refresh_token = secrets.token_urlsafe(32)
    old_hash_token = hashlib.sha256(old_token.encode("utf-8")).hexdigest()
    new_hash_token = hashlib.sha256(new_refresh_token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)

    result, user_id = RefreshTokenService.refresh_token_rotation(
        old_hash_token=old_hash_token,
        new_hash_token=new_hash_token,
        now=now,
    )
    
    if not result:
        return False, None

    try:
        access_token = jwt.encode(
            payload={
                "sub": str(user_id),
                "iat": now,
                "exp": now + timedelta(minutes=15),
            },
            key=PRIVATE_KEY,
            algorithm="RS256",
        )
    except Exception:
        logger.exception("access token generation failed user_id=%s", user_id)
        return False, None

    return True, {"access_token": access_token, "refresh_token": new_refresh_token}
