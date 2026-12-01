import os

import numpy as np

from boadata.core import DataNode, DataTree


class NpzArrayNode(DataNode):
    node_type = "NumPy array"

    def __init__(self, parent, key):
        super().__init__(parent=parent, uri=f"{parent.uri}::{key}")
        self.key = key

    def load_children(self):
        pass

    @property
    def data_object(self):
        from boadata.data.numpy_types import NumpyArray

        return NumpyArray.from_uri(self.uri)

    @property
    def title(self):
        return self.key


@DataTree.register_tree
class NpzTree(DataTree):
    node_type = "NumPy .npz archive"

    @classmethod
    def accepts_uri(cls, uri):
        return bool(uri) and os.path.isfile(uri) and uri.endswith(".npz")

    def __init__(self, uri, parent=None):
        super().__init__(parent=parent, uri=uri)
        with np.load(uri, allow_pickle=False) as archive:
            self.keys = list(archive.files)

    @property
    def title(self):
        return os.path.basename(self.uri) + " (npz)"

    @property
    def data_object(self):
        # The archive itself is a collection of arrays, see children.
        return None

    def load_children(self):
        for key in self.keys:
            self.add_child(NpzArrayNode(self, key))
