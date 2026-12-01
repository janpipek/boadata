# ruff: noqa: F401
from . import file, numpy

try:
    # Dependence on h5py
    from . import hdf5
except ImportError:
    pass

from . import sql

try:
    # Dependence on duckdb
    from . import duckdb
except ImportError:
    pass

try:
    # Dependence on scipy
    from . import matlab
except ImportError:
    pass

try:
    from . import excel
except ImportError:
    pass

try:
    from . import google_storage
except ImportError:
    pass
