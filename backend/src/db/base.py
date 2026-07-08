"""Declarative base. Kept separate from the engine so importing the models
(needed by Alembic and by the worker) does not create a connection pool."""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
