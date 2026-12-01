from __future__ import annotations

import numpy as np
import pytest

import boadata
from boadata.core import (
    BoadataError,
    ConversionNotFoundError,
    DataObject,
    DataTree,
    InvalidInnerDataError,
    LoadError,
    UnknownTypeNameError,
    UnsupportedDataUriError,
    UnsupportedNativeTypeError,
    UnsupportedTreeUriError,
    UnsupportedUriError,
    exceptions,
)


@pytest.mark.parametrize("name", exceptions.__all__)
def test_all_exceptions_derive_from_boadata_error(name):
    assert issubclass(getattr(exceptions, name), BoadataError)


def test_boadata_error_is_not_runtime_error():
    assert not issubclass(BoadataError, RuntimeError)


@pytest.mark.parametrize(
    "exc_type, std_base",
    [
        (UnsupportedDataUriError, ValueError),
        (UnsupportedTreeUriError, ValueError),
        (UnknownTypeNameError, LookupError),
        (ConversionNotFoundError, LookupError),
        (UnsupportedNativeTypeError, TypeError),
        (InvalidInnerDataError, TypeError),
    ],
)
def test_standard_library_bases(exc_type, std_base):
    assert issubclass(exc_type, std_base)


def test_from_native_unsupported_type():
    with pytest.raises(UnsupportedNativeTypeError):
        boadata.wrap(object())


def test_wrap_without_force_returns_native():
    obj = object()
    assert boadata.wrap(obj, force=False) is obj


def test_convert_to_unknown_type_name():
    array = boadata.wrap(np.arange(3))
    with pytest.raises(UnknownTypeNameError):
        array.convert("no_such_type")


def test_load_unsupported_uri(tmp_path):
    path = tmp_path / "file.unknown_extension"
    path.write_text("x")
    with pytest.raises(UnsupportedDataUriError):
        boadata.load(str(path))


def test_load_failure_is_load_error(tmp_path):
    path = tmp_path / "broken.npy"
    path.write_text("not a numpy file")
    with pytest.raises(LoadError) as info:
        boadata.load(str(path))
    assert isinstance(info.value.__cause__, ExceptionGroup)


def test_tree_unsupported_uri(tmp_path):
    with pytest.raises(UnsupportedUriError):
        boadata.tree(str(tmp_path / "does_not_exist"))


def test_node_without_data_object_returns_none(tmp_path):
    (tmp_path / "file.unknown_extension").write_text("x")
    tree = boadata.tree(str(tmp_path))
    assert tree.data_object is None
    assert tree["file.unknown_extension"].data_object is None


def test_data_tree_from_uri_sets_uri_not_parent(tmp_path):
    import boadata.trees  # noqa: F401

    tree = DataTree.from_uri(str(tmp_path))
    assert tree.uri == str(tmp_path)
    assert tree.parent is None


def test_data_object_from_uri_on_subclass():
    class Dummy(DataObject):
        type_name = "dummy"

    with pytest.raises(UnsupportedDataUriError):
        Dummy.from_uri("anything")
