import numpy as np
import pytest

import boadata
from boadata.core import UnsupportedDataUriError
from boadata.data.numpy_types import NumpyArray
from boadata.trees.numpy import NpzTree


@pytest.fixture
def npz_path(tmp_path):
    path = tmp_path / "data.npz"
    np.savez(path, a=np.arange(5), b=np.zeros((2, 3)))
    return str(path)


def test_load_npy(tmp_path):
    path = str(tmp_path / "x.npy")
    np.save(path, np.arange(4))
    do = boadata.load(path)
    assert isinstance(do, NumpyArray)
    assert np.array_equal(do.inner_data, np.arange(4))
    assert len(do) == 4


def test_load_npz_key(npz_path):
    do = boadata.load(f"{npz_path}::b")
    assert do.shape == (2, 3)


def test_load_npz_single_array(tmp_path):
    path = str(tmp_path / "single.npz")
    np.savez(path, only=np.ones(3))
    do = boadata.load(path)
    assert do.uri == f"{path}::only"


def test_load_npz_multiple_arrays_requires_key(npz_path):
    with pytest.raises(UnsupportedDataUriError, match="a, b"):
        boadata.load(npz_path)


def test_load_npz_missing_key(npz_path):
    with pytest.raises(UnsupportedDataUriError, match="available: a, b"):
        boadata.load(f"{npz_path}::c")


def test_npz_tree(npz_path):
    tree = boadata.tree(npz_path)
    assert isinstance(tree, NpzTree)
    assert [child.title for child in tree.children] == ["a", "b"]
    assert tree.children[1].data_object.shape == (2, 3)
