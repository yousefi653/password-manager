from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    pass


# ==========================================
# User Model
# ==========================================


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    username: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    vault: Mapped["Vault | None"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    auth_sessions: Mapped[list["AuthSession"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


# ==========================================
# Vault Model
# ==========================================


class Vault(Base):
    __tablename__ = "vaults"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    user: Mapped["User"] = relationship(
        back_populates="vault",
    )

    # ---------- KEK / KDF ----------

    kdf_algorithm: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    salt: Mapped[bytes] = mapped_column(
        LargeBinary,
        nullable=False,
    )

    key_length: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    kdf_data: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )

    # ---------- DEK ----------

    encrypted_dek: Mapped[bytes] = mapped_column(
        LargeBinary,
        nullable=False,
    )

    dek_nonce: Mapped[bytes] = mapped_column(
        LargeBinary,
        nullable=False,
    )

    # ---------- Timestamps ----------

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    data: Mapped[list["Data"]] = relationship(
        back_populates="vault",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


# ==========================================
# Data Model
# ==========================================


class Data(Base):
    __tablename__ = "data"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    vault_id: Mapped[int] = mapped_column(
        ForeignKey("vaults.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Many-to-One: Data -> Vault
    vault: Mapped["Vault"] = relationship(
        back_populates="data",
    )

    encrypted_data: Mapped[bytes] = mapped_column(
        LargeBinary,
        nullable=False,
    )

    data_nonce: Mapped[bytes] = mapped_column(
        LargeBinary,
        nullable=False,
    )

    # ---------- Timestamps ----------

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


# ==========================================
# Authentication Session Model
# ==========================================


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    user: Mapped["User"] = relationship(
        back_populates="auth_sessions",
    )

    client_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


# ==========================================
# Refresh Token Model
# ==========================================


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    hash_token: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
    )

    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("auth_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    session: Mapped["AuthSession"] = relationship(
        back_populates="refresh_tokens",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    replaced_by: Mapped[int | None] = mapped_column(
        ForeignKey("refresh_tokens.id"),
        nullable=True,
    )
