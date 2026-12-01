import pytest

from boadata.core import DataObject


class TestFromUriAcceptsKwargs:
    def test_avro(self, tmp_path):
        fastavro = pytest.importorskip("fastavro")
        from boadata.data.avro_types import AvroFile

        schema = {
            "type": "record",
            "name": "Row",
            "fields": [{"name": "a", "type": "int"}],
        }
        path = tmp_path / "data.avro"
        with open(path, "wb") as f:
            fastavro.writer(f, schema, [{"a": 1}, {"a": 2}])

        origin = DataObject(uri="origin")
        avro = AvroFile.from_uri(str(path), source=origin)
        assert avro.source() is origin

    def test_parquet(self, tmp_path):
        pd = pytest.importorskip("pandas")
        pytest.importorskip("pyarrow")
        from boadata.data.parquet_types import ParquetFile

        path = tmp_path / "data.parquet"
        pd.DataFrame({"a": [1, 2]}).to_parquet(path)

        parquet = ParquetFile.from_uri(str(path), unused_option=True)
        assert parquet.inner_data["a"].tolist() == [1, 2]
