from datetime import datetime, timezone
from sqlalchemy import DateTime, create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.types import TypeDecorator
from .settings import settings


def now():
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator):
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None:
            if value.tzinfo is None:
                raise ValueError("Timezone required")
            return value.astimezone(timezone.utc)

    def process_result_value(self, value, dialect):
        return value.replace(tzinfo=timezone.utc) if value and value.tzinfo is None else value


class Base(DeclarativeBase):
    pass


def make_engine(url, *, pool_size=5, max_overflow=3):
    kw = (
        {"connect_args": {"check_same_thread": False}}
        if url.startswith("sqlite")
        else {"pool_size": pool_size, "max_overflow": max_overflow, "pool_pre_ping": True}
    )
    engine = create_engine(url, **kw)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

    return engine


_engine = None
_factory = None


def factory():
    global _engine, _factory
    if _factory is None:
        cfg = settings()
        _engine = make_engine(cfg.database_url, pool_size=cfg.database_pool_size,
                              max_overflow=cfg.database_max_overflow)
        _factory = sessionmaker(_engine, expire_on_commit=False)
    return _factory


def get_db():
    with factory()() as db:
        try:
            yield db
        finally:
            db.rollback()
