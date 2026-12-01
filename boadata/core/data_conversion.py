from __future__ import annotations

from collections import OrderedDict
from typing import TYPE_CHECKING

from boadata.core.exceptions import (
    ConversionError,
    ConversionNotApplicableError,
    RegistrationError,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any, Type, Union

    from boadata.core import DataObject


class DataConversion:
    """

    :type _type1: type
    :type type_name1: str
    :type _type2: type
    :type type_name2: str

    """

    def __init__(
        self,
        type_name1: Union[str, Type[DataObject]],
        type_name2: Union[str, Type[DataObject]],
        method: Callable[..., DataObject] | None = None,
        condition: Callable[[Any], bool] | None = None,
    ):
        self._type1: type[DataObject] | None = None
        self._type2: type[DataObject] | None = None

        # Unify arguments
        if isinstance(type_name1, type):
            self._type1 = type_name1
            type_name1 = type_name1.type_name
        if isinstance(type_name2, type):
            self._type2 = type_name2
            type_name2 = type_name2.type_name

        self.type_name1 = type_name1
        self.type_name2 = type_name2

        self.method = method
        # Not `self.condition`: that would shadow the `condition` decorator below.
        self._condition = condition

    registered_conversions = OrderedDict()

    def _register(self) -> None:
        DataConversion.registered_conversions[(self.type_name1, self.type_name2)] = self

    def applies(self, origin) -> bool:
        # Unify arguments
        target_type_name = self.type_name2

        # print("Conversion check: ", origin.type_name, " to ", target_type_name)

        # print("Checking against origin = ", self.type_name1)
        if origin.type_name != self.type_name1:
            return False

        # print("Checking against target = ", self.type_name2)
        if target_type_name != self.type_name2:
            return False

        if self._condition and not self._condition(origin):
            return False
        return True

    #
    # def get_required_arguments(self, data_object):
    #     """
    #
    #     :rtype: dict(str, str)
    #
    #     You can override this
    #     """
    #     return OrderedDict()

    @property
    def type1(self) -> type[DataObject]:
        from .data_object import DataObject

        if not self._type1:
            self._type1 = DataObject.registered_types[self.type_name1]
        return self._type1

    @property
    def type2(self) -> type[DataObject]:
        from .data_object import DataObject

        if not self._type2:
            self._type2 = DataObject.registered_types[self.type_name2]
        return self._type2

    def convert(self, origin, check=True, **kwargs):
        if check and not self.applies(origin):
            raise ConversionNotApplicableError(
                f"Cannot convert this {self.type_name1} to {self.type_name2}."
            )
        return self._convert(origin, **kwargs)

    def _convert(self, origin, **kwargs):
        if self.method is None:
            raise ConversionError(
                f"No conversion method defined from {self.type_name1} to {self.type_name2}."
            )
        return self.method(origin, **kwargs)

    @staticmethod
    def register(type1, type2, condition=None):
        def wrap(method):
            conversion = DataConversion(
                type1, type2, method=method, condition=condition
            )
            conversion._register()
            return method

        return wrap

    @staticmethod
    def condition(cond):
        def wrap(method):
            method.condition = cond
            return method

        return wrap

    @staticmethod
    def discover(cls: Type[DataObject]) -> None:
        """Automatically find and register conversions in an object.

        These might be defined in both directions as methods:
        - __to_another_type__
        - __from_another_type__
        """
        for key in dir(cls):
            if key.startswith("__to_") and key.endswith("__"):
                other_type = key[5:-2]
                attr = getattr(cls, key)
                if hasattr(attr, "condition"):
                    condition = attr.condition
                else:
                    condition = None
                if cls.type_name != other_type:
                    DataConversion.register(
                        cls.type_name, other_type, condition=condition
                    )(attr)
            if key.startswith("__from_") and key.endswith("__"):
                other_type = key[7:-2]
                attr = getattr(cls, key)
                if hasattr(attr, "condition"):
                    condition = attr.condition
                else:
                    condition = None
                if cls.type_name != other_type:
                    DataConversion.register(
                        other_type, cls.type_name, condition=condition
                    )(attr)

    @classmethod
    def enable_to(cls, type2, condition=None, **kwargs):
        def wrap(type1):
            if type1._registered:
                raise RegistrationError(
                    "Cannot decorate already registered types with conversions."
                )
            _require_type_name(type1)
            kwargs["condition"] = condition
            conversion = cls(type1, type2, **kwargs)
            conversion._register()
            return type1

        return wrap

    @classmethod
    def enable_from(cls, type1, condition=None, **kwargs):
        def wrap(type2):
            _require_type_name(type2)
            kwargs["condition"] = condition
            conversion = cls(type1, type2, **kwargs)
            conversion._register()
            return type2

        return wrap


def _require_type_name(boadata_type: type[DataObject]) -> None:
    # Without a type_name, the conversion would be registered under None and
    # never apply. Base classes should define __to_*__ / __from_*__ methods.
    if boadata_type.type_name is None:
        raise RegistrationError(
            f"Cannot register conversions for {boadata_type.__name__}: it has no "
            "type_name. Use __to_<type>__ / __from_<type>__ methods on base classes."
        )


class ChainConversion(DataConversion):
    """Conversion that has an intermediate data type."""

    def __init__(self, type_name1, type_name2, through, condition=None, pass_kwargs=[]):
        super(ChainConversion, self).__init__(
            type_name1=type_name1, type_name2=type_name2, condition=condition
        )
        self.through = through
        self.pass_kwargs = pass_kwargs

    def _convert(self, origin, **kwargs):
        second_kwargs = {}
        for arg in self.pass_kwargs:
            second_kwargs[arg] = kwargs.pop(arg)
        intermediate = origin.convert(self.through, **kwargs)
        final = intermediate.convert(self.type_name2, **second_kwargs)
        final.source = self
        return final


class IdentityConversion(DataConversion):
    """Conversion that does not change internal data type."""

    def _convert(self, origin, **kwargs):
        return self.type2(inner_data=origin.inner_data, source=origin)


class ConstructorConversion(DataConversion):
    """Conversion that uses constructor for conversion of inner data."""

    def _convert(self, origin, **kwargs):
        real_type = self.type2.real_type
        if real_type is None:
            raise ConversionError(
                f"{self.type2.__name__} has no real_type to construct inner data with."
            )
        new_inner_data = real_type(origin.inner_data)
        return self.type2(inner_data=new_inner_data, source=origin)


class MethodConversion(DataConversion):
    """Conversion that uses a method of the origin class."""

    def __init__(self, type_name1, type_name2, method_name, condition=None):
        super(MethodConversion, self).__init__(
            type_name1=type_name1, type_name2=type_name2, condition=condition
        )
        self.method_name = method_name

    def _convert(self, origin, **kwargs):
        method = getattr(origin.inner_data, self.method_name)
        new_inner_data = method(**kwargs)
        return self.type2(inner_data=new_inner_data, source=origin)
