"""SQLite persistence API assembled from focused repository mixins."""
from .base import DB_SCHEMA_VERSION, RUN_TRANSITIONS, SQLiteStoreBase, canonical_json, record_content_hash
from .records import RecordMixin
from .operations import OperationsMixin
from .audit import AuditMixin


class SQLiteStore(SQLiteStoreBase, RecordMixin, OperationsMixin, AuditMixin):
    """Local SQLite store with records, controlled transitions, and audit verification."""


__all__ = ["SQLiteStore", "DB_SCHEMA_VERSION", "RUN_TRANSITIONS", "canonical_json", "record_content_hash"]