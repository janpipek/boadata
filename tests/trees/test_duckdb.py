import pytest

duckdb = pytest.importorskip("duckdb")

from boadata import tree  # noqa: E402
from boadata.trees.duckdb import DuckDBTree  # noqa: E402


@pytest.fixture
def duckdb_file(tmp_path):
    path = tmp_path / "test.duckdb"
    with duckdb.connect(str(path)) as con:
        con.execute("CREATE TABLE b (x INTEGER)")
        con.execute("CREATE TABLE a (y INTEGER)")
        con.execute("INSERT INTO a VALUES (1), (2)")
        con.execute("CREATE VIEW v AS SELECT * FROM a")
        con.execute("CREATE SCHEMA s")
        con.execute("CREATE TABLE s.u (z INTEGER)")
    return path


class TestDuckDBTree:
    def test_from_path(self, duckdb_file):
        db = tree(str(duckdb_file))
        assert isinstance(db, DuckDBTree)
        assert db.uri == str(duckdb_file)
        assert db.child_names == ["a", "b", "v", "s"]

    def test_from_url(self, duckdb_file):
        assert isinstance(tree(f"duckdb:///{duckdb_file}"), DuckDBTree)

    def test_rejects_table_uri(self, duckdb_file):
        assert not DuckDBTree.accepts_uri(f"{duckdb_file}::a")

    def test_table_nodes(self, duckdb_file):
        db = tree(str(duckdb_file))
        a, _, v, _ = db.children
        assert a.uri == f"{duckdb_file}::a"
        assert a.data_object.shape == (2, 1)
        assert v.node_type == "SQL View"
        assert not a.has_subtree()

    def test_schema(self, duckdb_file):
        schema = tree(str(duckdb_file)).children[-1]
        assert schema.title == "s"
        (u,) = schema.children
        assert u.uri.endswith("::s.u")
        assert u.data_object.columns == ["z"]
