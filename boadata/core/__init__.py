"""Classes for data abstraction used in boadata."""

from .data_conversion import DataConversion
from .data_node import DataNode
from .data_object import DataObject
from .data_properties import DataProperties
from .data_tree import DataTree
from .exceptions import (
    BoadataError,
    ConversionError,
    ConversionNotApplicableError,
    ConversionNotFoundError,
    InvalidInnerDataError,
    LoadError,
    RegistrationError,
    UnknownTypeNameError,
    UnsupportedDataUriError,
    UnsupportedNativeTypeError,
    UnsupportedOperationError,
    UnsupportedTreeUriError,
    UnsupportedUriError,
)

__all__ = [
    "BoadataError",
    "ConversionError",
    "ConversionNotApplicableError",
    "ConversionNotFoundError",
    "DataConversion",
    "DataNode",
    "DataObject",
    "DataProperties",
    "DataTree",
    "InvalidInnerDataError",
    "LoadError",
    "RegistrationError",
    "UnknownTypeNameError",
    "UnsupportedDataUriError",
    "UnsupportedNativeTypeError",
    "UnsupportedOperationError",
    "UnsupportedTreeUriError",
    "UnsupportedUriError",
]
