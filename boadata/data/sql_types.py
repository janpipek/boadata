"""Data objects backed by SQLAlchemy-accessible databases.

URIs:

- ``<sqlalchemy-url>`` - a whole database (e.g. ``sqlite:///data.db``,
  ``postgresql://user@host/db``); browsable with ``boa-tree``.
- ``<sqlalchemy-url>::<table>`` or ``<sqlalchemy-url>::<schema>.<table>``
  - a single table or view.
- ``query@<sqlalchemy-url>::<SQL>`` - result of an arbitrary query.

Plain paths to SQLite files (``.db``, ``.sqlite``, ``.sqlite3``) are accepted
in place of the SQLAlchemy URL, and ``~`` is expanded in SQLite paths.
"""

from __future__ import annotations

import functools
import os

import pandas as pd
import sqlalchemy as sa
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, NoSuchModuleError

from boadata.core.data_conversion import ChainConversion
from boadata.core.data_object import DataObject
from boadata.core.exceptions import UnsupportedDataUriError
from boadata.data.pandas_types import PandasDataFrameBase

SQLITE_EXTENSIONS = (".db", ".sqlite", ".sqlite3")

# Handled by dedicated (non-SQLAlchemy) types, see duckdb_types
NATIVE_BACKENDS = {"duckdb"}

TABLE_SEPARATOR = "::"


def normalize_db_url(db: str) -> str | None:
    """Turn a SQLAlchemy URL or a SQLite file path into a SQLAlchemy URL.

    Returns None if the string is neither (or the dialect is not installed).
    """
    if not db:
        return None
    path = os.path.expanduser(db)
    if os.path.splitext(path)[1].lower() in SQLITE_EXTENSIONS and os.path.isfile(path):
        return "sqlite:///" + os.path.abspath(path)
    try:
        url = make_url(db)
        url.get_dialect()  # Raises if the dialect is unknown
    except (ArgumentError, NoSuchModuleError, ValueError):
        return None
    if url.get_backend_name() in NATIVE_BACKENDS:
        return None
    if url.get_backend_name() == "sqlite" and url.database:
        url = url.set(database=os.path.expanduser(url.database))
    return url.render_as_string(hide_password=False)


def split_uri(uri: str) -> tuple[str | None, str | None]:
    """Split URI into (normalized database URL, table name or None)."""
    if not uri:
        return None, None
    if TABLE_SEPARATOR in uri:
        db, table = uri.rsplit(TABLE_SEPARATOR, 1)
        if not table:
            return None, None
    else:
        db, table = uri, None
    return normalize_db_url(db), table


@functools.cache
def get_engine(db_url: str) -> sa.Engine:
    return sa.create_engine(db_url)


def reflect_table(engine: sa.Engine, name: str) -> sa.Table:
    """Reflect a table or view, supporting the ``schema.table`` notation."""
    inspector = sa.inspect(engine)
    schema = None
    if "." in name and not (
        inspector.has_table(name) or name in inspector.get_view_names()
    ):
        schema, name = name.split(".", 1)
    return sa.Table(name, sa.MetaData(), schema=schema, autoload_with=engine)


@DataObject.register_type()
@DataObject.proxy_methods(
    "select_rows",
    "select_columns",
    "sample_rows",
    "sort_by",
    "query",
    "sql",
    through="pandas_data_frame",
    same_class=False,
)
@ChainConversion.enable_to("csv", through="pandas_data_frame", pass_kwargs=("uri",))
class DatabaseTable(DataObject):
    """A table (or view) in a database, loaded lazily."""

    type_name = "db_table"

    real_type = sa.Table

    def __init__(self, inner_data: sa.Table, *, engine: sa.Engine, **kwargs):
        super().__init__(inner_data=inner_data, **kwargs)
        self.engine = engine

    @classmethod
    def accepts_uri(cls, uri: str) -> bool:
        db_url, table = split_uri(uri)
        return bool(db_url and table)

    @classmethod
    def from_uri(cls, uri: str, **kwargs) -> DatabaseTable:
        db_url, table_name = split_uri(uri)
        if not (db_url and table_name):
            raise UnsupportedDataUriError(f"Not a database table URI: {uri}")
        engine = get_engine(db_url)
        table = reflect_table(engine, table_name)
        return cls(inner_data=table, engine=engine, uri=uri, **kwargs)

    @property
    def name(self) -> str:
        return self.inner_data.name

    @property
    def ndim(self) -> int:
        return 2

    @property
    def shape(self) -> tuple[int, int]:
        query = sa.select(sa.func.count()).select_from(self.inner_data)
        with self.engine.connect() as connection:
            rows = connection.execute(query).scalar_one()
        return (rows, len(self.columns))

    @property
    def columns(self) -> list[str]:
        return [col.name for col in self.inner_data.columns]

    def __getitem__(self, item):
        return self.convert("pandas_data_frame")[item]

    def __to_pandas_data_frame__(self, **kwargs):
        with self.engine.connect() as connection:
            df = pd.read_sql(sa.select(self.inner_data), connection)
        data_frame_type = DataObject.registered_types["pandas_data_frame"]
        return data_frame_type(inner_data=df, source=self)


@DataObject.register_type()
class DatabaseQuery(PandasDataFrameBase):
    type_name = "db_query"

    PREFIX = "query@"

    @classmethod
    def from_uri(cls, uri: str, **kwargs) -> DatabaseQuery:
        db, query = uri[len(cls.PREFIX) :].split(TABLE_SEPARATOR, 1)
        engine = get_engine(normalize_db_url(db))
        with engine.connect() as connection:
            inner_data = pd.read_sql_query(sa.text(query), connection)
        return cls(inner_data=inner_data, uri=uri, **kwargs)

    @classmethod
    def accepts_uri(cls, uri: str) -> bool:
        if not uri or not uri.startswith(cls.PREFIX):
            return False
        db, sep, query = uri[len(cls.PREFIX) :].partition(TABLE_SEPARATOR)
        return bool(sep and query and normalize_db_url(db))
