"""Exceptions raised by boadata.

Hierarchy::

    BoadataError
    ├── RegistrationError
    ├── UnknownTypeNameError
    ├── UnsupportedUriError
    │   ├── UnsupportedDataUriError
    │   └── UnsupportedTreeUriError
    ├── LoadError
    ├── UnsupportedNativeTypeError
    ├── InvalidInnerDataError
    ├── ConversionError
    │   ├── ConversionNotFoundError
    │   └── ConversionNotApplicableError
    └── UnsupportedOperationError
"""

from __future__ import annotations

__all__ = [
    "BoadataError",
    "ConversionError",
    "ConversionNotApplicableError",
    "ConversionNotFoundError",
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


class BoadataError(Exception):
    """Base class for all errors raised by boadata itself."""


class RegistrationError(BoadataError, TypeError):
    """A data type, tree or conversion was declared or registered incorrectly."""


class UnknownTypeNameError(BoadataError, LookupError):
    """No data type is registered under the given `type_name`."""


class UnsupportedUriError(BoadataError, ValueError):
    """The URI does not identify anything that boadata can open."""


class UnsupportedDataUriError(UnsupportedUriError):
    """The URI does not identify a data object of any registered type, or of the requested type."""


class UnsupportedTreeUriError(UnsupportedUriError):
    """The URI does not identify the root of any registered tree, or of the requested tree."""


class LoadError(BoadataError):
    """The URI identifies a supported source, but reading it failed; see `__cause__` for details."""


class UnsupportedNativeTypeError(BoadataError, TypeError):
    """No data type is registered to wrap native objects of this Python type."""


class InvalidInnerDataError(BoadataError, TypeError):
    """The inner data passed to a data object does not match its `real_type`."""


class ConversionError(BoadataError):
    """Base class for failures to convert a data object to another type."""


class ConversionNotFoundError(ConversionError, LookupError):
    """No conversion is registered between the source and target types."""


class ConversionNotApplicableError(ConversionError, ValueError):
    """A conversion exists, but its condition rejects this particular object."""


class UnsupportedOperationError(BoadataError):
    """The data object does not support the requested operation."""
