from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# ==========================================
# User Model
# ==========================================


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)

    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    vault: Mapped["Vault | None"] = relationship(back_populates="user", uselist=False)


# ==========================================
# Vault Model
# ==========================================


class Vault(Base):
    __tablename__ = "vaults"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), unique=True, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="vault")

    # ---------- KEK / KDF ----------

    kdf_algorithm: Mapped[str] = mapped_column(String(50), nullable=False)

    salt: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)

    key_length: Mapped[int] = mapped_column(Integer, nullable=False)

    kdf_data: Mapped[dict] = mapped_column(JSON, nullable=False)

    # ---------- DEK ----------

    encrypted_dek: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)

    dek_nonce: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)

    # ---------- Timestamps ----------

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    data: Mapped[list["Data"]] = relationship(back_populates="vault")


# ==========================================
# Data Model
# ==========================================


class Data(Base):
    __tablename__ = "data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    vault_id: Mapped[int] = mapped_column(ForeignKey("vaults.id"), nullable=False)

    vault: Mapped["Vault"] = relationship(back_populates="data")

    encrypted_data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)

    data_nonce: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)

    # ---------- Timestamps ----------

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
