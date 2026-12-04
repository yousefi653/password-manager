import os
from datetime import datetime

from pydantic import BaseModel, EmailStr
from sqlalchemy import and_, create_engine, exists, func, or_, select
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session, sessionmaker

from server.app.core.config import settings
from server.app.models import Base, Data, User, Vault

if not all([settings.VAULT_OWNER_PASSWORD, settings.VAULT_OWNER_USER, settings.DB_NAME]):
    raise RuntimeError("Missing database environment variables")

url = URL.create(
    drivername="postgresql+psycopg",
    username=settings.VAULT_OWNER_USER,
    password=settings.VAULT_OWNER_PASSWORD,
    host="localhost",
    database=settings.DB_NAME,
)

engine = create_engine(url)

class SignupUser(BaseModel):
    username: str
    email: EmailStr
    password: str


class LoginUser(BaseModel):
    email: EmailStr
    username: str | None
    password: str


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
        password=settings.DB_VAULT_APP_PASSWORD,
        database=settings.DB_NAME,
        host="localhost",
    )
    engine = create_engine(url=url)
    SessionLocal = sessionmaker(bind=engine, autoflush=True, expire_on_commit=True)

    @classmethod
    def get_session(cls) -> Session:
        return cls.SessionLocal()


class UserService:
    @staticmethod
    def create_user(
        username: str,
        email: str,
        password_hash: str,
    ) -> int:

        with DatabaseService.get_session() as session:
            user = User(
                username=username,
                email=email,
                password_hash=password_hash,
                is_verified=False,
            )

            session.add(user)
            session.commit()

            return user.id

    @staticmethod
    def user_exists(email: str | None, username: str | None) -> bool:
        conditions = []

        if email:
            conditions.append(User.email == email)
        if username:
            conditions.append(User.username == username)

        if not conditions:
            return False

        with DatabaseService.get_session() as session:
            stmt = select(exists().where(or_(*conditions)))
            return bool(session.scalar(statement=stmt))

    @staticmethod
    def get_user_data(email: str | None, username: str | None) -> UserData | None:
        conditions = []

        if email:
            conditions.append(User.email == email)
        if username:
            conditions.append(User.username == username)

        if not conditions:
            return None

        with DatabaseService.get_session() as session:
            stmt = select(User).where(or_(*conditions))
            user = session.scalars(statement=stmt).first()

            if not user:
                return None

            return UserData(
                id=user.id,
                email=user.email,
                username=user.username,
                password_hash=user.password_hash,
                is_verified=user.is_verified,
                created_at=user.created_at,
                updated_at=user.updated_at,
            )
