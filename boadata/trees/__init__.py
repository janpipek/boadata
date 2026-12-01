from . import file, numpy

try:
    # Dependence on h5py
    from . import hdf5
except:
    pass

try:
    # Dependence on pydataset
    from . import pydaset
except:
    pass
from . import sql

try:
    # Dependence on scipy
    from . import matlab
except:
    pass

try:
    from . import excel
except:
    pass

try:
    from . import dw
except:
    pass


try:
    from . import google_storage
except ImportError:
    pass
