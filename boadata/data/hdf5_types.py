import weakref

import h5py
import numpy as np

from boadata.core import DataObject
from boadata.core.data_conversion import ChainConversion
from boadata.core.data_object import (
    InvalidDataObjectError,
    UnknownDataObjectError,
)
from boadata.data.mixins import GetItemMixin


@DataObject.register_type(default=True)
@ChainConversion.enable_to(
    "pandas_data_frame", through="numpy_array", condition=lambda x: x.ndim == 2
)
@ChainConversion.enable_to(
    "pandas_series", through="numpy_array", condition=lambda x: x.ndim == 1
)
@ChainConversion.enable_to(
    "csv", through="numpy_array", condition=lambda x: x.ndim <= 2
)
class Hdf5Dataset(DataObject):
    real_type = h5py.Dataset

    type_name = "hdf5_dataset"

    def __init__(self, inner_data=None, uri=None, source=None, **kwargs):
        if inner_data is not None:
            super().__init__(inner_data=inner_data, uri=uri, source=source, **kwargs)
            return
        # Lazy variant: keep only the URI, re-open the file on each access.
        if not uri:
            raise InvalidDataObjectError("Either inner_data or uri must be given.")
        self._inner_data = None
        self.uri = uri
        if source is not None:
            self.source = weakref.ref(source)

    @property
    def inner_data(self) -> h5py.Dataset:
        """The h5py dataset.

        If the object was created lazily (from URI), the file is opened read-only
        on each access and closes once the returned dataset is no longer referenced.
        """
        if self._inner_data is not None:
            return self._inner_data
        file, path = self.uri.split("::", 1)
        return h5py.File(file, "r")[path]

    @inner_data.setter
    def inner_data(self, value: h5py.Dataset) -> None:
        self._inner_data = value

    @property
    def shape(self):
        return self.inner_data.shape

    @property
    def ndim(self):
        return len(self.shape)

    def __to_numpy_array__(self):
        data = np.array(self.inner_data)
        numpy_type = DataObject.registered_types["numpy_array"]
        return numpy_type(data, source=self)

    @classmethod
    def __from_numpy_array__(cls, data_object, uri, **kwargs):
        file, dataset = uri.split("::", 1)
        with h5py.File(file, "a") as h5file:
            h5file.create_dataset(dataset, data=data_object.inner_data)
        return cls(uri=uri, source=data_object)

    @classmethod
    def accepts_uri(cls, uri):
        if not uri or "::" not in uri:
            return False
        file, _ = uri.split("::", 1)
        try:
            return h5py.is_hdf5(file)
        except OSError:
            return False

    @classmethod
    def from_uri(cls, uri, **kwargs):
        file, path = uri.split("::", 1)
        with h5py.File(file, "r") as h5file:
            if not isinstance(h5file.get(path), h5py.Dataset):
                raise UnknownDataObjectError(f"'{path}' in {file} is not a dataset.")
        return cls(uri=uri, **kwargs)


@DataObject.register_type()
@ChainConversion.enable_to("csv", through="pandas_data_frame")
class Hdf5Table(DataObject, GetItemMixin):
    real_type = h5py.Dataset

    type_name = "hdf5_table"

    @classmethod
    def accepts_uri(cls, uri):
        # TODO: Fix this
        return False

    @property
    def columns(self):
        import re

        attrs = dict(self.inner_data.attrs)
        ncols = len([1 for key in attrs.keys() if re.match("FIELD_\\d+_NAME", key)])
        return [attrs["FIELD_{0}_NAME".format(i)].decode() for i in range(ncols)]

    @property
    def ndim(self):
        return 2

    @property
    def shape(self):
        return len(self.inner_data), len(self.columns)

    def __to_xy_dataseries__(self, x, y, **kwargs):
        return self.convert("pandas_data_frame", **kwargs).convert(
            "xy_dataseries", x=x, y=y
        )

    def __to_pandas_data_frame__(self):
        import pandas as pd

        df = pd.DataFrame(
            dict({key: pd.Series(self.inner_data[key]) for key in self.columns})
        )
        df = df[self.columns]
        pd_type = DataObject.registered_types["pandas_data_frame"]
        return pd_type(
            df, source=self
        )  # , name=self.inner_data.attrs["TITLE"].decode())
