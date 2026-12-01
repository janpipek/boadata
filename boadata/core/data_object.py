from __future__ import annotations

import weakref
from collections import OrderedDict
from typing import TYPE_CHECKING, Final

import numexpr as ne
import numpy as np

from boadata.core.data_conversion import DataConversion
from boadata.core.exceptions import (
    ConversionNotFoundError,
    InvalidInnerDataError,
    LoadError,
    RegistrationError,
    UnknownTypeNameError,
    UnsupportedDataUriError,
    UnsupportedNativeTypeError,
    UnsupportedOperationError,
)

if TYPE_CHECKING:
    from typing import Any, Callable, ClassVar, List, Optional, Tuple, TypeVar, Union

    DataObjectT = TypeVar("DataObjectT", bound=type["DataObject"])


class _DataObjectRegistry:
    registered_types: Final[OrderedDict] = OrderedDict()

    registered_default_types = {}

    @staticmethod
    def register_type(
        default: bool = False,
    ) -> Callable[[DataObjectT], DataObjectT]:
        """Decorator that registers the data type

        :param default: Whether to serve as DataObject.from_native handler
           for the real type of the data object.

        Automatically discovers conversion in the form of __to_type__ and __from_type__
        (see DataConversion.discover)
        """
        if isinstance(default, type):
            raise RegistrationError(
                "Invalid use of decorator. Please, use DataObject.register_type() "
            )

        def wrap(boadata_type: DataObjectT) -> DataObjectT:
            DataObject.registered_types[boadata_type.type_name] = boadata_type
            DataConversion.discover(boadata_type)
            if default:
                DataObject.registered_default_types[boadata_type.real_type] = (
                    boadata_type
                )
            boadata_type._registered = True
            return boadata_type

        return wrap


class _DataObjectConversions:
    """DataObject methods related to conversions."""

    @classmethod
    def accepts_uri(cls, uri: str) -> bool:
        return False

    @classmethod
    def from_uri(cls, uri: str, **kwargs) -> DataObject:
        """ "Create an object of this class from an URI.

        :param uri: URI in the odo sense

        This method should be overridden in daughter classes.

        When called as DataObject.from_uri, it first tries to find an appropriate class
        by checking all registered types.
        """
        if cls == DataObject:
            declined: list[UnsupportedDataUriError] = []
            failures: list[Exception] = []
            for type_ in DataObject.registered_types.values():
                if type_.accepts_uri(uri):
                    try:
                        return type_.from_uri(uri, **kwargs)
                    except UnsupportedDataUriError as exc:
                        # The type declined the URI after a closer look.
                        declined.append(exc)
                    except Exception as exc:
                        exc.add_note(f"Raised by {type_.__name__}.from_uri")
                        failures.append(exc)
            if failures:
                raise LoadError(f"Cannot load '{uri}'.") from ExceptionGroup(
                    f"All candidate types failed to load '{uri}'", failures
                )
            if len(declined) == 1:
                raise declined[0]
            if declined:
                raise UnsupportedDataUriError(
                    f"Cannot interpret '{uri}'."
                ) from ExceptionGroup("All candidate types declined", declined)
            raise UnsupportedDataUriError(f"Cannot interpret '{uri}'.")
        else:
            raise UnsupportedDataUriError(
                f"Cannot interpret '{uri}' as {cls.__name__}."
            )

    @classmethod
    def from_native(cls: type[DataObject], native_object: Any, **kwargs) -> DataObject:
        """

        :param native_object:
        :param kwargs:
        :return:

        Is idempotent
        """
        if cls == DataObject:
            if isinstance(native_object, DataObject):
                return native_object
            boadata_type = DataObject.registered_default_types.get(type(native_object))
            if not boadata_type:
                raise UnsupportedNativeTypeError(
                    "Cannot interpret native object of the type {0}.".format(
                        type(native_object)
                    )
                )
            return boadata_type.from_native(native_object, **kwargs)
        else:
            if isinstance(native_object, DataObject):
                return native_object.convert(cls.type_name, **kwargs)
            return cls(inner_data=native_object, **kwargs)

    def is_convertible_to(
        self: DataObject, new_type_name: Union[str, type[DataObject]]
    ) -> bool:
        """ """
        if isinstance(new_type_name, type):
            new_type, new_type_name = new_type_name, new_type_name.type_name
        else:
            if new_type_name not in DataObject.registered_types:
                return False
            new_type = DataObject.registered_types[new_type_name]
        if isinstance(self, new_type):
            return True
        if (self.type_name, new_type_name) not in DataConversion.registered_conversions:
            return False
        conversion = DataConversion.registered_conversions[
            (self.type_name, new_type_name)
        ]
        return conversion.applies(self)

    @classmethod
    def is_convertible_from(cls: type[DataObject], data_object: DataObject) -> bool:
        return data_object.is_convertible_to(cls)

    @property
    def allowed_conversions(self: DataObject) -> List[Tuple[str, str]]:
        return [
            key
            for (key, conversion) in DataConversion.registered_conversions.items()
            if key[0] == self.type_name and conversion.applies(self)
        ]

    def convert(self: DataObject, new_type_name: str, **kwargs) -> DataObject:
        """Convert to another boadata-supported type.

        Auto-conversion returns the same object.
        Default implementation is based on odo.
        """
        if not new_type_name:
            available = [
                key[1]
                for key in DataConversion.registered_conversions.keys()
                if key[0] == self.__class__.type_name
            ]
            raise TypeError(
                "convert() missing 1 required positional argument: 'new_type_name', available argument values: {0}".format(
                    ", ".join(available)
                )
            )
        if new_type_name not in DataObject.registered_types:
            raise UnknownTypeNameError(f"Unknown data type: '{new_type_name}'.")
        new_type = DataObject.registered_types[new_type_name]
        if isinstance(self, new_type):
            return self
        conversion = DataConversion.registered_conversions.get(
            (self.__class__.type_name, new_type_name)
        )
        if not conversion:
            available = [
                key[1]
                for key in DataConversion.registered_conversions.keys()
                if key[0] == self.__class__.type_name
            ]
            raise ConversionNotFoundError(
                "Unknown conversion from {0} to {1}. Available: {2}".format(
                    self.__class__.type_name, new_type_name, ", ".join(available)
                )
            )
        return conversion.convert(self, new_type, **kwargs)


class _DataObjectInterface:
    """

    Possible methods:
    - add_column(key, expression, **kwargs) - based on evaluate
    -
    """

    @property
    def shape(self: DataObject) -> tuple[int, ...]:
        """Shape of the data.

        Example: Shape of the 4x3 matrix is (4, 3)
        """
        if hasattr(self.inner_data, "shape"):
            return tuple(self.inner_data.shape)
        return ()

    @property
    def ndim(self: DataObject) -> int:
        """Dimensionality of the data.

        Example: A 4x3 matrix has dimensionality 2.
        """
        if hasattr(self.inner_data, "ndim"):
            return int(self.inner_data.ndim)
        else:
            return len(self.shape)

    @property
    def size(self: DataObject) -> int:
        if hasattr(self.inner_data, "size"):
            return int(self.inner_data.size)
        else:
            from functools import reduce
            from operator import mul

            return reduce(mul, self.shape, 1)

    @property
    def dtype(self: DataObject):
        if hasattr(self.inner_data, "dtype"):
            return self.inner_data.dtype
        else:
            return None

    @property
    def columns(self: DataObject) -> list[str] | None:
        """Column names (in multidimensional mappings, the value variables)

        Default variant understands pandas DataFrames
        """
        if hasattr(self.inner_data, "columns"):
            return list(self.inner_data.columns.values)
        else:
            return None

    @property
    def name(self: DataObject) -> str | None:
        if hasattr(self.inner_data, "name"):
            return self.inner_data.name
        else:
            return None


class DataObject(_DataObjectRegistry, _DataObjectConversions, _DataObjectInterface):
    """A basic object that contains data representable by boadata.

    :type registered_types: OrderedDict[str, type]
    :param source: From where we obtained the object (kept as weak reference)

    It is necessary to keep all arguments keyword (enforceable in Python 3).
    """

    _registered: ClassVar[bool] = False

    def __init__(
        self,
        inner_data: Any = None,
        uri: Optional[str] = None,
        source: Optional[DataObject] = None,
        **kwargs,
    ):
        if self.real_type and not isinstance(inner_data, self.real_type):
            if inner_data is None:
                raise InvalidInnerDataError(
                    f"{type(self).__name__} requires inner_data of type "
                    f"`{self.real_type.__name__}`."
                )
            raise InvalidInnerDataError(
                f"Invalid type of inner data: `{type(inner_data).__name__}` "
                f"instead of expected `{self.real_type.__name__}`."
            )
        self.inner_data = inner_data
        self.uri = uri
        if source is not None:
            self.source = weakref.ref(source)

    real_type: ClassVar[type | None] = None

    # Every registered type sets this; only unregistered (base) classes keep None.
    type_name: ClassVar[str] = None  # ty: ignore[invalid-assignment]

    @property
    def title(self) -> str:
        return repr(self)

    def __repr__(self):
        return '{0}("{1}")'.format(self.__class__.__name__, self.uri)

    @staticmethod
    def proxy_methods(
        *methods: str,
        wrap: bool = True,
        unwrap_args: bool = True,
        same_class: bool = True,
        through: Optional[str] = None,
    ):
        """Decorator to apply on DataObject descendants.

        :param wrap: Whether to wrap result
        :param unwrap_args: Whether to unwrap arguments
        :param same_class: Whether to try to convert to self's class
        :param through: if None, done via inner_data, otherwise through a named type

        It is not possible to proxy slots, but it is possible to inherit proxied slots :-)
        """
        import boadata

        def wrapper(boadata_type):
            method_names = methods

            def make_method(method_name):
                def proxied_method(self, *args, **kwargs):
                    if unwrap_args:
                        args = [boadata.unwrap(arg) for arg in args]
                        kwargs = {
                            key: boadata.unwrap(value) for key, value in kwargs.items()
                        }

                    if through:
                        native_method = getattr(self.convert(through), method_name)
                    else:
                        native_method = getattr(self.inner_data, method_name)
                    result = native_method(*args, **kwargs)
                    if not wrap:
                        return result
                    elif same_class and isinstance(result, self.real_type):
                        return self.__class__.from_native(result)
                    else:
                        try:
                            return DataObject.from_native(result)
                        except UnsupportedNativeTypeError:
                            return result

                return proxied_method

            for method_name in method_names:
                setattr(boadata_type, method_name, make_method(method_name))
            return boadata_type

        return wrapper

    def evaluate(self, expression: str, wrap: bool = True) -> Any:
        """Do calculation on columns of the dataset.

        :param expression: a valid expression
        :param wrap: whether to convert back to DataObject or return the native result

        Based on numexpr library
        """
        getitem = getattr(self, "__getitem__", None)
        columns = self.columns
        if getitem is None or columns is None:
            raise UnsupportedOperationError(
                f"Object {type(self).__name__} does not support column expressions."
            )
        local_dict = {
            col: getitem(col).inner_data for col in columns if isinstance(col, str)
        }
        global_dict = {"nan": np.nan, "inf": np.inf}
        result = ne.evaluate(expression, local_dict=local_dict, global_dict=global_dict)
        if wrap:
            return DataObject.from_native(result, source=self)
        else:
            return result

    def where(self, condition: str, sql: bool = False) -> "DataObject":
        """Choose a subset of a dataset.

        :param condition: a valid condition returning boolean
        :param sql: if True, the condition is evaluated as sql WHERE clause
        """
        if sql:
            sql_method = getattr(self, "sql", None)
            if sql_method is None:
                raise UnsupportedOperationError(
                    "Object {0} does not support SQL.".format(self.__class__.__name__)
                )
            query = "SELECT * FROM data WHERE {0}".format(condition)
            return sql_method(query, table_name="data")
        else:
            # TODO: Allow to be lambda
            import numpy as np

            if not self.size:
                mask = []
            else:
                mask = self.evaluate(condition, wrap=False)
                if mask.dtype != np.dtype(bool):
                    raise ValueError(
                        "The result of condition has to be a boolean array"
                    )
            return DataObject.from_native(self.inner_data[mask], source=self)

    def apply_native(self, method_name: str, *args, **kwargs):
        """Apply a method defined on the native object.

        If possible, converts the result to DataObject.
        """
        # TODO: Check that it is ok (see proxy etc., consider a clever proxy attribute)
        method = getattr(self.inner_data, method_name)
        result = method(*args, **kwargs)
        try:
            result = DataObject.from_native(result)
        except UnsupportedNativeTypeError:
            pass
        return result
