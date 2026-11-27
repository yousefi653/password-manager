from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError


class PasswordService:
    ph = PasswordHasher(time_cost=3, memory_cost=1024 * 64, parallelism=4)

    @classmethod
    def hash_password(cls, password: str) -> str:
        return cls.ph.hash(password)

    @classmethod
    def verify_password(cls, password: str, hashed_pw: str) -> bool:
        try:
            return cls.ph.verify(hashed_pw, password)
        except VerifyMismatchError:
            return False

    @classmethod
    def needs_rehash(cls, hashed_pw: str) -> bool:
        return cls.ph.check_needs_rehash(hashed_pw)
