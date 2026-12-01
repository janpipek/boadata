import sqlite3

import pytest

from boadata.data.sql_types import DatabaseQuery, DatabaseTable, normalize_db_url


@pytest.fixture
def sqlite_file(tmp_path):
    path = tmp_path / "test.db"
    with sqlite3.connect(path) as con:
        con.execute("CREATE TABLE person (id INTEGER PRIMARY KEY, name TEXT)")
        con.executemany(
            "INSERT INTO person (name) VALUES (?)", [("Alice",), ("Bob",), ("Eve",)]
        )
        con.execute("CREATE VIEW short_names AS SELECT * FROM person WHERE id < 3")
    return path


class TestAcceptsUri:
    def test_schema_uri(self):
        valid_uris = [
            "postgresql://hostname::tablename",
            "sqlite:///relative/path/to/myfile.db::tablename",
            "sqlite:////absolute/path/to/myfile.db::tablename",
            "postgresql://host/db::schema.tablename",
        ]

        invalid_urls = [
            "unknown://schema::tablename",
            "no::schema_no_file",
            "sqlite:////absolute/path/to/myfile.db::",
            "sqlite:////absolute/path/to/myfile.db",
        ]

        for uri in valid_uris:
            assert DatabaseTable.accepts_uri(uri), uri

        for uri in invalid_urls:
            assert not DatabaseTable.accepts_uri(uri), uri

    def test_sqlite_file_uris(self, sqlite_file):
        assert DatabaseTable.accepts_uri(f"{sqlite_file}::person")
        assert not DatabaseTable.accepts_uri(str(sqlite_file))

    def test_query_uri(self, sqlite_file):
        assert DatabaseQuery.accepts_uri(f"query@{sqlite_file}::SELECT 1")
        assert not DatabaseQuery.accepts_uri(f"query@{sqlite_file}")


class TestNormalizeDbUrl:
    def test_file_path(self, sqlite_file):
        assert normalize_db_url(str(sqlite_file)) == f"sqlite:///{sqlite_file}"

    def test_expands_home(self, sqlite_file, monkeypatch):
        monkeypatch.setenv("HOME", str(sqlite_file.parent))
        assert normalize_db_url("~/test.db") == f"sqlite:///{sqlite_file}"
        assert normalize_db_url("sqlite:///~/test.db") == f"sqlite:///{sqlite_file}"

    def test_invalid(self):
        assert normalize_db_url("unknown://x") is None
        assert normalize_db_url("/no/such/file.db") is None


class TestDatabaseTable:
    def test_load(self, sqlite_file):
        table = DatabaseTable.from_uri(f"{sqlite_file}::person")
        assert table.columns == ["id", "name"]
        assert table.shape == (3, 2)
        df = table.convert("pandas_data_frame")
        assert list(df.inner_data["name"]) == ["Alice", "Bob", "Eve"]

    def test_view(self, sqlite_file):
        view = DatabaseTable.from_uri(f"{sqlite_file}::short_names")
        assert view.shape == (2, 2)

    def test_query(self, sqlite_file):
        result = DatabaseQuery.from_uri(
            f"query@{sqlite_file}::SELECT name FROM person WHERE id = 2"
        )
        assert list(result.inner_data["name"]) == ["Bob"]
