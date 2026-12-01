"""Data objects backed by DuckDB database files (native duckdb API).

URIs:

- ``path/to/file.duckdb`` or ``duckdb:///path/to/file.duckdb`` - a database;
  browsable with ``boa-tree``.
- ``<database>::<table>`` or ``<database>::<schema>.<table>`` - a table or view.
- ``query@<database>::<SQL>`` - result of an arbitrary query.

Databases are always opened read-only and ``~`` is expanded in paths.
"""

from __future__ import annotations

import functools
import os

import duckdb
import pandas as pd

from boadata.core.data_conversion import ChainConversion
from boadata.core.data_object import DataObject
from boadata.core.exceptions import UnsupportedDataUriError
from boadata.data.pandas_types import PandasDataFrameBase

DUCKDB_EXTENSIONS = (".duckdb", ".ddb")

URL_PREFIX = "duckdb:///"

TABLE_SEPARATOR = "::"


def normalize_db_path(db: str) -> str | None:
    """Turn a DuckDB URL or file path into an absolute path to an existing file.

    Plain paths must have a DuckDB extension; ``duckdb:///`` URLs may have any.
    """
    if not db:
        return None
    if db.startswith(URL_PREFIX):
        path = db[len(URL_PREFIX) :]
    elif os.path.splitext(db)[1].lower() in DUCKDB_EXTENSIONS:
        path = db
    else:
        return None
    path = os.path.expanduser(path)
    if not os.path.isfile(path):
        return None
    return os.path.abspath(path)


def split_uri(uri: str) -> tuple[str | None, str | None]:
    """Split URI into (absolute database path, table name or None)."""
    if not uri:
        return None, None
    if TABLE_SEPARATOR in uri:
        db, table = uri.rsplit(TABLE_SEPARATOR, 1)
        if not table:
            return None, None
    else:
        db, table = uri, None
    return normalize_db_path(db), table


@functools.cache
def connect(path: str) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(path, read_only=True)


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def list_tables(
    connection: duckdb.DuckDBPyConnection,
) -> list[tuple[str, str, bool]]:
    """All tables and views in the database as (schema, name, is_view)."""
    rows = connection.execute(
        """
        SELECT table_schema, table_name, table_type = 'VIEW'
        FROM information_schema.tables
        WHERE table_catalog = current_database()
        ORDER BY table_type = 'VIEW', table_schema, table_name
        """
    ).fetchall()
    return [(schema, name, is_view) for schema, name, is_view in rows]


def resolve_table_name(
    connection: duckdb.DuckDBPyConnection, name: str
) -> tuple[str, str]:
    """Find (schema, table) for a name, supporting ``schema.table`` notation."""
    tables = {(schema, table) for schema, table, _ in list_tables(connection)}
    default_schema = connection.execute("SELECT current_schema()").fetchall()[0][0]
    if (default_schema, name) in tables:
        return default_schema, name
    if "." in name:
        schema, table = name.split(".", 1)
        if (schema, table) in tables:
            return schema, table
    raise UnsupportedDataUriError(f"Table not found in DuckDB database: {name}")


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
class DuckDBTable(DataObject):
    """A table (or view) in a DuckDB database, loaded lazily."""

    type_name = "duckdb_table"

    real_type = duckdb.DuckDBPyRelation

    @classmethod
    def accepts_uri(cls, uri: str) -> bool:
        path, table = split_uri(uri)
        return bool(path and table)

    @classmethod
    def from_uri(cls, uri: str, **kwargs) -> DuckDBTable:
        path, table_name = split_uri(uri)
        if not (path and table_name):
            raise UnsupportedDataUriError(f"Not a DuckDB table URI: {uri}")
        connection = connect(path)
        schema, table = resolve_table_name(connection, table_name)
        relation = connection.sql(
            f"SELECT * FROM {quote_identifier(schema)}.{quote_identifier(table)}"
        )
        return cls(inner_data=relation, uri=uri, **kwargs)

    @property
    def ndim(self) -> int:
        return 2

    @property
    def shape(self) -> tuple[int, int]:
        return self.inner_data.shape

    @property
    def columns(self) -> list[str]:
        return list(self.inner_data.columns)

    @property
    def dtype(self):
        return None

    def __getitem__(self, item):
        return self.convert("pandas_data_frame")[item]

    def __to_pandas_data_frame__(self, **kwargs):
        data_frame_type = DataObject.registered_types["pandas_data_frame"]
        return data_frame_type(inner_data=self.inner_data.df(), source=self)


@DataObject.register_type()
class DuckDBQuery(PandasDataFrameBase):
    type_name = "duckdb_query"

    PREFIX = "query@"

    @classmethod
    def accepts_uri(cls, uri: str) -> bool:
        if not uri or not uri.startswith(cls.PREFIX):
            return False
        db, sep, query = uri[len(cls.PREFIX) :].partition(TABLE_SEPARATOR)
        return bool(sep and query and normalize_db_path(db))

    @classmethod
    def from_uri(cls, uri: str, **kwargs) -> DuckDBQuery:
        db, query = uri[len(cls.PREFIX) :].split(TABLE_SEPARATOR, 1)
        inner_data: pd.DataFrame = connect(normalize_db_path(db)).sql(query).df()
        return cls(inner_data=inner_data, uri=uri, **kwargs)
