import pytest

duckdb = pytest.importorskip("duckdb")

from boadata import load  # noqa: E402
from boadata.data.duckdb_types import (  # noqa: E402
    DuckDBQuery,
    DuckDBTable,
    normalize_db_path,
)
from boadata.data.sql_types import DatabaseTable  # noqa: E402


@pytest.fixture
def duckdb_file(tmp_path):
    path = tmp_path / "test.duckdb"
    with duckdb.connect(str(path)) as con:
        con.execute("CREATE TABLE person (id INTEGER, name VARCHAR)")
        con.execute("INSERT INTO person VALUES (1, 'Alice'), (2, 'Bob'), (3, 'Eve')")
        con.execute("CREATE VIEW short_names AS SELECT * FROM person WHERE id < 3")
        con.execute("CREATE SCHEMA extra")
        con.execute('CREATE TABLE extra."odd ""name""" (q DOUBLE)')
    return path


class TestUris:
    def test_normalize(self, duckdb_file, monkeypatch):
        monkeypatch.setenv("HOME", str(duckdb_file.parent))
        expected = str(duckdb_file)
        assert normalize_db_path(str(duckdb_file)) == expected
        assert normalize_db_path(f"duckdb:///{duckdb_file}") == expected
        assert normalize_db_path("~/test.duckdb") == expected
        assert normalize_db_path("duckdb:///~/test.duckdb") == expected

    def test_invalid(self, duckdb_file):
        assert normalize_db_path("/no/such/file.duckdb") is None
        assert normalize_db_path(str(duckdb_file.with_suffix(".csv"))) is None

    def test_accepts(self, duckdb_file):
        assert DuckDBTable.accepts_uri(f"{duckdb_file}::person")
        assert not DuckDBTable.accepts_uri(str(duckdb_file))
        assert not DuckDBTable.accepts_uri(f"{duckdb_file}::")
        assert DuckDBQuery.accepts_uri(f"query@{duckdb_file}::SELECT 1")

    def test_not_claimed_by_sqlalchemy(self, duckdb_file):
        assert not DatabaseTable.accepts_uri(f"{duckdb_file}::person")
        assert not DatabaseTable.accepts_uri(f"duckdb:///{duckdb_file}::person")


class TestDuckDBTable:
    def test_load(self, duckdb_file):
        table = load(f"{duckdb_file}::person")
        assert isinstance(table, DuckDBTable)
        assert table.columns == ["id", "name"]
        assert table.shape == (3, 2)
        df = table.convert("pandas_data_frame")
        assert list(df.inner_data["name"]) == ["Alice", "Bob", "Eve"]

    def test_view(self, duckdb_file):
        assert DuckDBTable.from_uri(f"{duckdb_file}::short_names").shape == (2, 2)

    def test_schema_and_quoting(self, duckdb_file):
        table = DuckDBTable.from_uri(f'{duckdb_file}::extra.odd "name"')
        assert table.columns == ["q"]

    def test_missing_table(self, duckdb_file):
        with pytest.raises(ValueError):
            DuckDBTable.from_uri(f"{duckdb_file}::nope")

    def test_proxied_methods(self, duckdb_file):
        table = DuckDBTable.from_uri(f"{duckdb_file}::person")
        assert table.select_rows(slice(0, 2)).shape == (2, 2)

    def test_query(self, duckdb_file):
        result = load(f"query@{duckdb_file}::SELECT name FROM person WHERE id = 2")
        assert isinstance(result, DuckDBQuery)
        assert list(result.inner_data["name"]) == ["Bob"]
