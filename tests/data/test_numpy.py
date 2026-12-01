import numpy as np
import pytest

from boadata.core.exceptions import UnsupportedOperationError
from boadata.data.numpy_types import NumpyArray


class TestNumpyWhere:
    @property
    def array(self):
        return NumpyArray(np.array([[0.5, 1.0], [1.5, 2.0]]))

    def test_lambda(self):
        assert np.allclose(
            self.array.where(lambda x: x > 1.0).inner_data, np.array([1.5, 2.0])
        )

    def test_function(self):
        pass

    def test_sql_is_unsupported(self):
        with pytest.raises(UnsupportedOperationError):
            self.array.where("x > 1", sql=True)


class TestNumpyToPandasSeries:
    def test_1d_array_converts(self):
        array = NumpyArray(np.array([1.0, 2.0, 3.0]))
        assert array.is_convertible_to("pandas_series")
        series = array.convert("pandas_series")
        assert series.type_name == "pandas_series"
        assert series.inner_data.tolist() == [1.0, 2.0, 3.0]

    def test_2d_array_does_not_convert(self):
        array = NumpyArray(np.array([[1.0, 2.0], [3.0, 4.0]]))
        assert not array.is_convertible_to("pandas_series")


if __name__ == "__main__":
    import pytest

    pytest.main(__file__)
