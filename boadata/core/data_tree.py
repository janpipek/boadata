from __future__ import annotations

from typing import TYPE_CHECKING

from boadata.core.exceptions import LoadError, UnsupportedTreeUriError

from .data_node import DataNode

if TYPE_CHECKING:
    from typing import List, Type


class DataTree(DataNode):
    """A node that forms the top in the tree view."""

    registered_trees: List[Type[DataTree]] = []

    @classmethod
    def accepts_uri(cls, uri: str) -> bool:
        return False

    @staticmethod
    def register_tree(cls: Type[DataTree]) -> Type[DataTree]:
        DataTree.registered_trees += [cls]
        return cls

    @classmethod
    def from_uri(cls, uri: str) -> DataTree:
        """Load a tree from some URI.

        When called on DataTree itself, all registered trees accepting the URI
        are tried and the last one that succeeds wins.
        """
        if cls is not DataTree:
            return cls(uri=uri)
        tree = None
        declined: list[UnsupportedTreeUriError] = []
        failures: list[Exception] = []
        for klass in DataTree.registered_trees:
            if klass.accepts_uri(uri):
                try:
                    tree = klass(uri=uri)
                except UnsupportedTreeUriError as exc:
                    # The tree declined the URI after a closer look.
                    declined.append(exc)
                except Exception as exc:
                    exc.add_note(f"Raised by {klass.__name__}")
                    failures.append(exc)
        if tree is not None:
            return tree
        if failures:
            raise LoadError(f"Cannot open '{uri}' as a tree.") from ExceptionGroup(
                f"All candidate trees failed to open '{uri}'", failures
            )
        if len(declined) == 1:
            raise declined[0]
        if declined:
            raise UnsupportedTreeUriError(
                f"No tree can be created from '{uri}'."
            ) from ExceptionGroup("All candidate trees declined", declined)
        raise UnsupportedTreeUriError(f"No tree can be created from '{uri}'.")

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}({self.uri})>"

    # mime_types = ()
