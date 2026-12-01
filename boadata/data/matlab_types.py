from numpy import size

from boadata.core import DataObject
from boadata.core.exceptions import LoadError

from .numpy_types import NumpyArrayBase
from .plotting_types import XYPlotDataSeriesBase


@DataObject.register_type()
class MatlabFigXYData(XYPlotDataSeriesBase):
    type_name = "matlab_fig_xy"

    @classmethod
    def accepts_uri(cls, uri: str) -> bool:
        return bool(uri) and uri.endswith(".fig")

    @classmethod
    def _from_oldmatlab(cls, uri: str, **kwargs) -> "MatlabFigXYData":
        from scipy.io import loadmat

        data = loadmat(uri, squeeze_me=True, struct_as_record=False)

        ax1 = data["hgS_070000"].children
        if size(ax1) > 1:
            ax1 = ax1[0]

        x = None
        y = None
        xlabel = "x"
        ylabel = "y"

        counter = 0
        for line in ax1.children:
            if line.type == "graph2d.lineseries":
                x = line.properties.XData
                y = line.properties.YData
            elif line.type == "text":
                if counter == 0:
                    # name of the plot?
                    pass
                if counter == 1:
                    xlabel = str(line.properties.String)
                elif counter == 2:
                    ylabel = str(line.properties.String)
                counter += 1

        if x is not None and y is not None:
            return cls(x=x, y=y, xname=xlabel, yname=ylabel, uri=uri)
        else:
            raise RuntimeError("No suitable figures found in {0}".format(uri))

    @classmethod
    def from_uri(cls, uri: str, **kwargs) -> "MatlabFigXYData":
        try:
            return cls._from_oldmatlab(uri, **kwargs)
        except RuntimeError as exc:
            raise LoadError(f"Cannot interpret MATLAB figure {uri}") from exc


@DataObject.register_type()
class OldMatlabData(NumpyArrayBase):
    type_name = "matlab_data"

    @classmethod
    def accepts_uri(cls, uri):
        if not uri:
            return False
        frags = uri.split("::")
        if len(frags) != 2:
            return False
        file, _ = frags
        return file.endswith(".mat")

    @classmethod
    def from_uri(cls, uri, **kwargs):
        from scipy.io import loadmat

        file, key = uri.split("::")
        data = loadmat(file)
        inner_path = key.split("/")
        for item in inner_path:
            data = data[item]
        return cls(inner_data=data, uri=uri)
