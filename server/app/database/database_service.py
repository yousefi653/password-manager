from datetime import datetime, timedelta
from typing import Literal

from pydantic import BaseModel, EmailStr
from sqlalchemy import and_, create_engine, exists, func, or_, select
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload, selectinload, sessionmaker

from server.app.core.config import settings
from server.app.models import AuthSession, Base, Data, RefreshToken, User, Vault
from server.logger import get_logger

logger = get_logger(__name__)


class SignupUser(BaseModel):
    username: str
    email: EmailStr
    password: str


class LoginUser(BaseModel):
    email: EmailStr
    username: str | None
    password: str
    client_type: Literal["web", "desktop"]


class UserData(BaseModel):
    id: int
    email: EmailStr
    username: str
    password_hash: str
    is_verified: bool
    created_at: datetime
    updated_at: datetime


class DatabaseService:
    url = URL.create(
        drivername="postgresql+psycopg",
        username=settings.DB_VAULT_APP_USERNAME,
        password=settings.DB_VAULT_APP_PASSWORD.get_secret_value(),
        database=settings.DB_NAME,
        host="localhost",
    )
    engine = create_engine(url=url)
    SessionLocal = sessionmaker(bind=engine, autoflush=True, expire_on_commit=True)

    @classmethod
    def get_session(cls) -> Session:
        logger.debug("database: opening session")
        return cls.SessionLocal()


class UserService:
    @staticmethod
    def create_user(
        username: str,
        email: str,
        password_hash: str,
    ) -> int:
        logger.info("create_user started username=%r email=%s", username, email)

        try:
            with DatabaseService.get_session() as session:
                user = User(
                    username=username,
                    email=email,
                    password_hash=password_hash,
                    is_verified=False,
                )

                session.add(user)
                session.commit()

                logger.info(
                    "user created id=%s username=%r email=%s",
                    user.id,
                    username,
                    email,
                )

                return user.id

        except SQLAlchemyError:
            logger.exception("create_user failed username=%r email=%s", username, email)
            raise

    @staticmethod
    def user_exists(email: str | None, username: str | None) -> bool:
        conditions = []

        if email:
            conditions.append(User.email == email)
        if username:
            conditions.append(User.username == username)

        if not conditions:
            logger.debug("user_exists: no lookup conditions provided")
            return False

        try:
            with DatabaseService.get_session() as session:
                stmt = select(exists().where(or_(*conditions)))
                result = bool(session.scalar(statement=stmt))
                logger.debug(
                    "user_exists email=%s username=%s exists=%s",
                    email,
                    username,
                    result,
                )
                return result
        except SQLAlchemyError:
            logger.exception("user_exists failed email=%s username=%s", email, username)
            raise

    @staticmethod
    def get_user_data(email: str | None, username: str | None) -> UserData | None:
        conditions = []

        if email:
            conditions.append(User.email == email)
        if username:
            conditions.append(User.username == username)

        if not conditions:
            logger.debug("get_user_data: no lookup conditions provided")
            return None

        try:
            with DatabaseService.get_session() as session:
                stmt = select(User).where(or_(*conditions))
                user = session.scalars(statement=stmt).first()

                if not user:
                    logger.debug(
                        "get_user_data: not found email=%s username=%s",
                        email,
                        username,
                    )
                    return None

                logger.debug(
                    "get_user_data: found id=%s email=%s username=%s",
                    user.id,
                    user.email,
                    user.username,
                )

                return UserData(
                    id=user.id,
                    email=user.email,
                    username=user.username,
                    password_hash=user.password_hash,
                    is_verified=user.is_verified,
                    created_at=user.created_at,
                    updated_at=user.updated_at,
                )
        except SQLAlchemyError:
            logger.exception(
                "get_user_data failed email=%s username=%s", email, username
            )
            raise


class RefreshTokenService:
    @staticmethod
    def create_refresh_token(
        user_id: int, client_type: str, hash_token: str, now: datetime
    ) -> bool:
        logger.info(
            "create_refresh_token started user_id=%s client_type=%s",
            user_id,
            client_type,
        )

        with DatabaseService.get_session() as session:
            try:
                auth_session = AuthSession(
                    user_id=user_id,
                    client_type=client_type,
                    expires_at=now + timedelta(weeks=4),
                )
                session.add(auth_session)

                session.flush()

                refresh_token = RefreshToken(
                    session_id=auth_session.id,
                    hash_token=hash_token,
                    expires_at=now + timedelta(weeks=2),
                )
                session.add(refresh_token)
                session.commit()

                logger.info(
                    "refresh token created session_id=%s user_id=%s",
                    auth_session.id,
                    user_id,
                )

                return True

            except SQLAlchemyError:
                session.rollback()
                logger.exception(
                    "create_refresh_token failed user_id=%s client_type=%s",
                    user_id,
                    client_type,
                )
                return False

    @staticmethod
    def revoke_refresh_token(
        hash_token: str,
        user_id: int,
        now: datetime,
    ) -> bool:

        with DatabaseService.get_session() as session:
            try:
                logger.info("Searching for refresh token")

                stmt = (
                    select(RefreshToken)
                    .options(
                        joinedload(RefreshToken.session).selectinload(
                            AuthSession.refresh_tokens
                        )
                    )
                    .where(RefreshToken.hash_token == hash_token)
                )

                refresh_token = session.scalars(stmt).one_or_none()

                if refresh_token is None:
                    logger.info("Refresh token not found")
                    return False

                auth_session = refresh_token.session

                if auth_session.user_id != user_id:
                    logger.warning(
                        "Session does not belong to user_id: %d",
                        user_id,
                    )
                    return False

                if auth_session.revoked_at is None:
                    auth_session.revoked_at = now

                for token in auth_session.refresh_tokens:
                    if token.revoked_at is None:
                        token.revoked_at = now

                session.commit()
                return True

            except SQLAlchemyError:
                session.rollback()
                logger.exception(
                    "Failed to revoke session for user_id: %d",
                    user_id,
                )
                return False
