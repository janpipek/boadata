import sqlite3

import pytest

from boadata import tree
from boadata.trees.sql import DatabaseTree


@pytest.fixture
def sqlite_file(tmp_path):
    path = tmp_path / "test.db"
    with sqlite3.connect(path) as con:
        con.execute("CREATE TABLE b (x INTEGER)")
        con.execute("CREATE TABLE a (y INTEGER)")
        con.execute("CREATE VIEW v AS SELECT * FROM a")
    return path


class TestDatabaseTree:
    def test_from_path(self, sqlite_file):
        db = tree(str(sqlite_file))
        assert isinstance(db, DatabaseTree)
        assert db.uri == f"sqlite:///{sqlite_file}"
        assert db.child_names == ["a", "b", "v"]

    def test_from_url(self, sqlite_file):
        db = tree(f"sqlite:///{sqlite_file}")
        assert isinstance(db, DatabaseTree)

    def test_rejects_table_uri(self, sqlite_file):
        assert not DatabaseTree.accepts_uri(f"{sqlite_file}::a")

    def test_table_nodes(self, sqlite_file):
        db = tree(str(sqlite_file))
        a = db.children[0]
        assert a.uri == f"sqlite:///{sqlite_file}::a"
        assert a.data_object.shape == (0, 1)
        assert db.children[2].node_type == "SQL View"

    def test_attached_schema(self, sqlite_file, tmp_path):
        import sqlalchemy as sa

        other = tmp_path / "other.db"
        with sqlite3.connect(other) as con:
            con.execute("CREATE TABLE z (q INTEGER)")
        db = tree(str(sqlite_file))
        with db.engine.connect():
            pass

        @sa.event.listens_for(db.engine, "connect")
        def attach(dbapi_con, _):
            dbapi_con.execute(f"ATTACH DATABASE '{other}' AS extra")

        db.engine.dispose()
        schema = db.children[-1]
        assert schema.title == "extra"
        z = schema.children[0]
        assert z.uri.endswith("::extra.z")
        assert z.data_object.columns == ["q"]
