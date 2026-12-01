from __future__ import annotations

from boadata.core import DataTree
from boadata.core.exceptions import UnsupportedTreeUriError
from boadata.data.duckdb_types import DuckDBTable, connect, list_tables, split_uri
from boadata.trees.sql import BaseDatabaseTree, SchemaNode


@DataTree.register_tree
class DuckDBTree(BaseDatabaseTree):
    """A DuckDB database file, read via the native duckdb API."""

    node_type = "DuckDB Database"

    table_type = DuckDBTable

    def __init__(self, uri: str, parent=None):
        path, table = split_uri(uri)
        if not path or table:
            raise UnsupportedTreeUriError(f"Not a DuckDB database URI: {uri}")
        super().__init__(parent, uri=path)

    @property
    def connection(self):
        return connect(self.uri)

    def load_children(self) -> None:
        default = self.connection.execute("SELECT current_schema()").fetchall()[0][0]
        tables = list_tables(self.connection)
        self.add_tables(
            self,
            [(name, is_view) for schema, name, is_view in tables if schema == default],
        )
        for schema in sorted({schema for schema, _, _ in tables} - {default}):
            self.add_child(SchemaNode(schema, self))

    def load_schema(self, node: SchemaNode) -> None:
        self.add_tables(
            node,
            [
                (name, is_view)
                for schema, name, is_view in list_tables(self.connection)
                if schema == node.schema
            ],
        )

    @property
    def title(self) -> str:
        return self.uri + " (DuckDB)"

    @classmethod
    def accepts_uri(cls, uri: str) -> bool:
        path, table = split_uri(uri)
        return bool(path) and table is None
