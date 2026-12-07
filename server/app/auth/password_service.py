from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from server.logger import get_logger

logger = get_logger(__name__)

class PasswordService:
    ph = PasswordHasher(time_cost=3, memory_cost=1024 * 64, parallelism=4)

    @classmethod
    def hash_password(cls, password: str) -> str:
        logger.debug("password: hashing password")
        return cls.ph.hash(password)

    @classmethod
    def verify_password(cls, password: str, hashed_pw: str) -> bool:
        try:
            result = cls.ph.verify(hashed_pw, password)
            logger.debug("password: verification succeeded")
            return result
        except VerifyMismatchError:
            logger.debug("password: verification failed (mismatch)")
            return False

    @classmethod
    def needs_rehash(cls, hashed_pw: str) -> bool:
        return cls.ph.check_needs_rehash(hashed_pw)
