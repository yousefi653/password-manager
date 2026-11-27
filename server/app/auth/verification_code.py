import secrets

from server.app.database.cache_service import RedisService
from server.logger import get_logger

logger = get_logger(__name__)


def generate_verification_code(user_email: str) -> str | None:
    logger.debug("Verification code requested for %s", user_email)

    count_key = f"{user_email}:verification_code:count"
    code_key = f"{user_email}:verification_code"
    limit_key = f"{user_email}:limit_reached"

    try:
        if RedisService.get(key=limit_key):
            logger.warning("Verification limit active for %s", user_email)
            return None

        count = int(RedisService.get(key=count_key) or 0)

        if count >= 5:
            RedisService.set(key=limit_key, value="true", ttl=3600)

            logger.warning("Verification limit reached for %s", user_email)
            return None

        code = f"{secrets.randbelow(1_000_000):06d}"

        RedisService.set(key=code_key, value=code, ttl=120)

        RedisService.increase(key=count_key)

        logger.info(
            "Verification code generated for %s (ttl=120s, attempts=%s)",
            user_email,
            count + 1,
        )

        return code

    except Exception:
        logger.exception("Failed to generate verification code for %s", user_email)
        raise
