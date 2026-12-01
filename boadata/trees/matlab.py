import os

from boadata.core import DataNode, DataTree


class OldMatlabNode(DataNode):
    def __init__(self, parent, key):
        super(OldMatlabNode, self).__init__(parent=parent, uri=parent.uri + "::" + key)
        self.data = self.parent.inner_dict[key]
        self.key = key

    @property
    def data_object(self):
        from boadata.data.matlab_types import OldMatlabData

        return OldMatlabData(inner_data=self.data, uri=self.uri)

    @property
    def title(self):
        return self.key


@DataTree.register_tree
class OldMatlabTree(DataTree):
    @classmethod
    def accepts_uri(cls, uri):
        return (
            uri
            and os.path.isfile(uri)
            and (uri.endswith(".mat") or uri.endswith(".fig"))
        )

    def __init__(self, path, parent=None):
        from scipy.io import loadmat

        super(OldMatlabTree, self).__init__(parent=parent, uri=path)
        self.inner_dict = loadmat(path)

    def load_children(self):
        for key in self.inner_dict.keys():
            self.add_child(OldMatlabNode(self, key))


# TODO: Consider this which I found in one kaggle notebook
# def mat_to_pandas(path):
#    mat = loadmat(path)
#    names = mat['dataStruct'].dtype.names
#    ndata = {n: mat['dataStruct'][n][0, 0] for n in names}
#    return pd.DataFrame(ndata['data'], columns=ndata['channelIndices'][0])
