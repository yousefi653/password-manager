from server.app.auth.email_service import Email, send_verification_email
from server.app.auth.password_service import PasswordService
from server.app.auth.verification_code import generate_verification_code
from server.app.database.cache_service import RedisService
from server.app.database.database_service import (
    LoginUser,
    SignupUser,
    UserService,
)
from server.logger import get_logger

logger = get_logger(__name__)


def signup(user_info: SignupUser) -> bool:
    logger.info("signup started")

    try:
        password_hash = PasswordService.hash_password(password=user_info.password)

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


def login(user_info: LoginUser) -> bool:
    logger.info("login started")

    user = UserService.get_user_data(email=LoginUser.email, username=LoginUser.username)
    if user is None:
        logger.warning("login failed for %s: user not found", user_info.email)
        return False

    return PasswordService.verify_password(
        password=user_info.password, hashed_pw=user.password_hash
    )
