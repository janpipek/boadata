from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Tuple

import numpy as np

from boadata.core import DataObject
from boadata.core.data_conversion import DataConversion
from boadata.core.exceptions import UnsupportedDataUriError, UnsupportedOperationError

from .mixins import (
    AsArrayMixin,
    CopyableMixin,
    GetItemMixin,
    IteratorMixin,
    NumericalMixin,
    StatisticsMixin,
)

if TYPE_CHECKING:
    from boadata.data.plotting_types import HistogramData


@DataObject.proxy_methods("__len__", wrap=False)
class NumpyArrayBase(DataObject, CopyableMixin, IteratorMixin):
    real_type = np.ndarray

    @property
    def shape(self) -> Tuple[int, ...]:
        return self.inner_data.shape

    def dropna(self, flatten: bool = False) -> DataObject:
        if self.ndim > 1 and not flatten:
            raise RuntimeError(
                "dropna not allowed for multidimensional arrays. Override by flatten=True"
            )
        x = self.inner_data
        return DataObject.from_native(x[~np.isnan(x)])

    @property
    def ndim(self) -> int:
        return self.inner_data.ndim

    @DataConversion.condition(lambda x: x.ndim <= 2)
    def __to_csv__(self, uri: str, **kwargs):
        np.savetxt(uri, self.inner_data, delimiter=",")
        csv_type = DataObject.registered_types["csv"]
        return csv_type.from_uri(uri, source=self)

    def __to_numpy_array__(self) -> "NumpyArray":
        return NumpyArray(inner_data=self.inner_data, source=self)

    @DataConversion.condition(lambda x: x.ndim == 1)
    def __to_pandas_series__(self, **kwargs):
        import pandas as pd

        klass = DataObject.registered_types["pandas_series"]
        return klass(inner_data=pd.Series(self.inner_data, **kwargs), source=self)

    @DataConversion.condition(lambda x: x.ndim == 2)
    def __to_pandas_data_frame__(self, name=None, columns=None, **kwargs):
        import pandas as pd

        data = pd.DataFrame(data=self.inner_data, columns=columns, **kwargs)
        klass = DataObject.registered_types["pandas_data_frame"]
        if not name:
            name = self.name
        return klass(inner_data=data, source=self, name=name)

    def __repr__(self):
        return "{0}(shape={1}, dtype={2})".format(
            self.__class__.__name__, self.shape, self.inner_data.dtype
        )

    def histogram(self, *args, **kwargs) -> HistogramData:
        data = self.inner_data
        if self.dtype.kind not in "iuf":
            raise UnsupportedOperationError(
                f"Histogram not supported for dtype {self.dtype}."
            )
            # import collections
            # map = collections.defaultdict(lambda: 0)
            # for item in data.flatten():
            #     map[item] += 1
            # pairs = ((key, map[key]) for key in sorted(map.keys()))
            # return collections.OrderedDict(pairs)
        else:
            from physt import h1

            inner_data = h1(data, **kwargs)
            from .plotting_types import HistogramData

            return HistogramData(inner_data=inner_data, source=self)

    def mode(self):
        """Mode interpreted as in scipy.mode"""
        from scipy import stats

        return stats.mode(self.inner_data, axis=None).mode

    def where(
        self, condition: str | Callable[[Any], bool], sql: bool = False
    ) -> DataObject:
        """Run a condition on numpy array.

        A callable is applied element-wise; anything else is handled by
        DataObject.where.
        """
        if not callable(condition):
            return super().where(condition, sql=sql)
        ufunc = np.frompyfunc(condition, 1, 1)
        indices = ufunc(self.inner_data).astype(bool)
        # raise RuntimeError("eee: {0}".format(indices.dtype))
        inner_data = self.inner_data[indices]
        return type(self)(inner_data=inner_data, source=self)


@DataObject.register_type(default=True)
@DataObject.proxy_methods("flatten")
class NumpyArray(
    NumpyArrayBase, GetItemMixin, StatisticsMixin, NumericalMixin, AsArrayMixin
):
    type_name = "numpy_array"

    @classmethod
    def accepts_uri(cls, uri: str) -> bool:
        if not uri:
            return False
        file, _, key = uri.partition("::")
        if key:
            return file.endswith(".npz")
        return file.endswith((".npy", ".npz"))

    @classmethod
    def from_uri(cls, uri: str, **kwargs) -> "NumpyArray":
        """Load an array from .npy file, or from .npz file (as file.npz::key).

        A bare .npz URI is accepted only if the archive contains a single array.
        """
        file, _, key = uri.partition("::")
        if file.endswith(".npy"):
            return cls(inner_data=np.load(file, allow_pickle=False), uri=uri)
        with np.load(file, allow_pickle=False) as archive:
            if not key:
                if len(archive.files) != 1:
                    raise UnsupportedDataUriError(
                        f"'{file}' contains multiple arrays "
                        f"({', '.join(archive.files)}); "
                        f"select one with '{file}::<key>'."
                    )
                key = archive.files[0]
            if key not in archive.files:
                raise UnsupportedDataUriError(
                    f"Array '{key}' not found in '{file}' "
                    f"(available: {', '.join(archive.files)})."
                )
            return cls(inner_data=archive[key], uri=f"{file}::{key}")

    @classmethod
    def random(cls, *shape) -> "NumpyArray":
        data = np.random.rand(*shape)
        return cls(inner_data=data)
