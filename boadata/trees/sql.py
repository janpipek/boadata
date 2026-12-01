from __future__ import annotations

import sqlalchemy as sa

from boadata.core import DataNode, DataTree
from boadata.data.sql_types import TABLE_SEPARATOR, DatabaseTable, get_engine, split_uri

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
    """A table or view in a database."""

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
    def db_tree(self) -> DatabaseTree:
        node = self.parent
        while not isinstance(node, DatabaseTree):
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
    def data_object(self) -> DatabaseTable:
        return DatabaseTable.from_uri(self.uri)

    def has_subtree(self) -> bool:
        return False


class SchemaNode(DataNode):
    """A non-default schema in a database."""

    node_type = "SQL Schema"

    def __init__(self, schema: str, parent: DataNode):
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
        add_tables(self, sa.inspect(self.parent.engine), schema=self.schema)


def add_tables(node: DataNode, inspector, schema: str | None = None) -> None:
    for name in sorted(inspector.get_table_names(schema=schema)):
        node.add_child(TableNode(name, node))
    for name in sorted(inspector.get_view_names(schema=schema)):
        node.add_child(TableNode(name, node, is_view=True))


@DataTree.register_tree
class DatabaseTree(DataTree):
    """Any database accessible via SQLAlchemy (or a SQLite file)."""

    node_type = "SQL Database"

    def __init__(self, uri: str, parent=None):
        db_url, table = split_uri(uri)
        if not db_url or table:
            raise RuntimeError(f"Not a database URI: {uri}")
        super().__init__(parent, uri=db_url)

    @property
    def engine(self) -> sa.Engine:
        return get_engine(self.uri)

    @property
    def data_object(self):
        return None

    def has_subtree(self) -> bool:
        return False

    def load_children(self) -> None:
        inspector = sa.inspect(self.engine)
        add_tables(self, inspector)
        default = inspector.default_schema_name
        for schema in sorted(inspector.get_schema_names()):
            if schema != default and schema not in SYSTEM_SCHEMAS:
                self.add_child(SchemaNode(schema, self))

    @property
    def title(self) -> str:
        return sa.engine.make_url(self.uri).render_as_string(hide_password=True)

    @classmethod
    def accepts_uri(cls, uri: str) -> bool:
        db_url, table = split_uri(uri)
        return bool(db_url) and table is None
