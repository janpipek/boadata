from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa

from boadata.core import DataNode, DataTree
from boadata.core.exceptions import UnsupportedTreeUriError
from boadata.data.sql_types import TABLE_SEPARATOR, DatabaseTable, get_engine, split_uri

if TYPE_CHECKING:
    from boadata.core import DataObject

# Schemas that are never interesting to browse
SYSTEM_SCHEMAS = {
    "information_schema",
    "pg_catalog",
    "pg_toast",
    "mysql",
    "performance_schema",
    "sys",
}


class TableNode(DataNode):
    """A table or view in a database (shared by all database trees)."""

    def __init__(self, table_name: str, parent: DataNode, *, is_view: bool = False):
        super().__init__(parent)
        self.table_name = table_name
        self.is_view = is_view

    @property
    def node_type(self) -> str:
        return "SQL View" if self.is_view else "SQL Table"

    @property
    def title(self) -> str:
        return self.table_name

    @property
    def db_tree(self) -> BaseDatabaseTree:
        node = self.parent
        while not isinstance(node, BaseDatabaseTree):
            node = node.parent
        return node

    @property
    def qualified_name(self) -> str:
        if isinstance(self.parent, SchemaNode):
            return f"{self.parent.schema}.{self.table_name}"
        return self.table_name

    @property
    def uri(self) -> str:
        return self.db_tree.uri + TABLE_SEPARATOR + self.qualified_name

    @property
    def data_object(self) -> DataObject:
        return self.db_tree.table_type.from_uri(self.uri)

    def has_subtree(self) -> bool:
        return False


class SchemaNode(DataNode):
    """A non-default schema in a database."""

    node_type = "SQL Schema"

    def __init__(self, schema: str, parent: BaseDatabaseTree):
        super().__init__(parent)
        self.schema = schema

    @property
    def title(self) -> str:
        return self.schema

    @property
    def data_object(self):
        return None

    def has_subtree(self) -> bool:
        return False

    def load_children(self) -> None:
        self.parent.load_schema(self)


class BaseDatabaseTree(DataTree):
    """Common behaviour of database trees.

    Subclasses define `table_type`, implement `load_children` (tables of the
    default schema + SchemaNode's) and `load_schema` (tables of one schema).
    """

    node_type = "SQL Database"

    table_type: type[DataObject]

    @property
    def data_object(self):
        return None

    def has_subtree(self) -> bool:
        return False

    def load_schema(self, node: SchemaNode) -> None:
        raise NotImplementedError

    @staticmethod
    def add_tables(node: DataNode, tables: list[tuple[str, bool]]) -> None:
        """Add (name, is_view) items, tables first, then views."""
        for name, is_view in sorted(tables, key=lambda t: (t[1], t[0])):
            node.add_child(TableNode(name, node, is_view=is_view))


@DataTree.register_tree
class DatabaseTree(BaseDatabaseTree):
    """Any database accessible via SQLAlchemy (or a SQLite file)."""

    table_type = DatabaseTable

    def __init__(self, uri: str, parent=None):
        db_url, table = split_uri(uri)
        if not db_url or table:
            raise UnsupportedTreeUriError(f"Not a database URI: {uri}")
        super().__init__(parent, uri=db_url)

    @property
    def engine(self) -> sa.Engine:
        return get_engine(self.uri)

    def _tables(self, schema: str | None = None) -> list[tuple[str, bool]]:
        inspector = sa.inspect(self.engine)
        return [(name, False) for name in inspector.get_table_names(schema=schema)] + [
            (name, True) for name in inspector.get_view_names(schema=schema)
        ]

    def load_children(self) -> None:
        self.add_tables(self, self._tables())
        inspector = sa.inspect(self.engine)
        default = inspector.default_schema_name
        for schema in sorted(inspector.get_schema_names()):
            if schema != default and schema not in SYSTEM_SCHEMAS:
                self.add_child(SchemaNode(schema, self))

    def load_schema(self, node: SchemaNode) -> None:
        self.add_tables(node, self._tables(node.schema))

    @property
    def title(self) -> str:
        return sa.engine.make_url(self.uri).render_as_string(hide_password=True)

    @classmethod
    def accepts_uri(cls, uri: str) -> bool:
        db_url, table = split_uri(uri)
        return bool(db_url) and table is None
