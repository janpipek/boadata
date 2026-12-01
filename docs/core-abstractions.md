# Core abstractions

`boadata.core` defines the small vocabulary everything else is built on.
There are two independent hierarchies, plus a conversion graph between data types:

| Concept          | Class            | Answers the question                       |
|------------------|------------------|--------------------------------------------|
| Data object      | `DataObject`     | *What is this data and what can I do with it?* |
| Conversion       | `DataConversion` | *How do I turn type A into type B?*        |
| Tree / node      | `DataTree`, `DataNode` | *What is inside this container, and where?* |

(`DataProperties` also lives in `core`, but nothing uses it.)

Trees are for **browsing** (`boa-tree`); data objects are for **looking at and
transforming data** (`boa-describe`, `boa-cat`, `boa-convert`, `boa-table`).
The two meet at `DataNode.data_object`, which turns a node into a data object.

---

## DataObject

A `DataObject` is a thin wrapper around a native Python object (a pandas
`DataFrame`, a numpy array, an `h5py.Dataset`, a SQLAlchemy table, …), stored
in `inner_data`. Every concrete type sets two class attributes:

- `type_name`: a unique string key used by the registry and in conversions
  (`"csv"`, `"pandas_data_frame"`, `"numpy_array"`, …).
- `real_type`: the expected class of `inner_data`. The constructor checks it
  with `isinstance`. `None` turns the check off.

An instance also has `uri` (where it came from, if anywhere) and, optionally,
`source`, which is a weak reference to the `DataObject` it was derived from.

### Registry

```python
@DataObject.register_type(default=True)
class NumpyArray(DataObject):
    type_name = "numpy_array"
    real_type = np.ndarray
```

`register_type()` does three things:

1. puts the class into `DataObject.registered_types[type_name]` (insertion-ordered);
2. calls `DataConversion.discover(cls)` to collect conversion methods (see below);
3. if `default=True`, records the class in `registered_default_types[real_type]`.
   `DataObject.from_native()` then uses it to wrap bare native objects.

Registration happens as an import side effect. `boadata/data/__init__.py`
imports every type module, and optional ones sit inside `try/except ImportError`.
Code that needs the registry populated must `import boadata.data` first. The
helpers in `boadata/__init__.py` (`load`, `wrap`, `tree`) do this for you.

### Construction

There are three entry points:

| Call | Behaviour |
|------|-----------|
| `DataObject.from_uri(uri)` | Goes through `registered_types` in registration order. The first type whose `accepts_uri(uri)` is true and whose `from_uri` does not raise wins. |
| `SomeType.from_uri(uri, **kw)` | Type-specific loader. Each concrete type overrides it. |
| `DataObject.from_native(obj)` | Looks up `type(obj)` (exact type, not subclasses) in `registered_default_types`. On a subclass, `SomeType.from_native(obj)` wraps `obj` directly, or converts it if it already is a `DataObject`. |

The public helpers are `boadata.load(uri, type=None)`, `boadata.wrap(obj)` and
`boadata.unwrap(obj)`.

### Generic interface

`DataObject` is assembled from three private mixins:

- `_DataObjectRegistry`: `register_type`.
- `_DataObjectConversions`: `accepts_uri`, `from_uri`, `from_native`, `convert`,
  `is_convertible_to`, `allowed_conversions`.
- `_DataObjectInterface`: `shape`, `ndim`, `size`, `dtype`, `columns`, `name`.
  Each property duck-types the matching attribute on `inner_data` and falls
  back to a neutral value.

On top of these, `DataObject` itself provides `title`, `evaluate(expr)`, a
column expression evaluated with numexpr; `where(cond, sql=False)`, a row
filter given as a numexpr mask or an SQL `WHERE`; and `apply_native(name, ...)`.

### Proxying native methods

`DataObject.proxy_methods(*names, wrap=True, unwrap_args=True, same_class=True,
through=None)` is a class decorator. It generates methods that forward to
`inner_data` (or to `self.convert(through)`), unwrap any `DataObject`
arguments, and wrap the result back into a `DataObject` when possible.
Behaviour shared across types is packaged this way as mixins in
`boadata/data/mixins.py`, for example `GetItemMixin` (`__getitem__`),
`StatisticsMixin` (`sum`, `mean`, …) and `NumericalMixin` (arithmetic dunders).

---

## DataConversion

Conversions are directed edges `(type_name1, type_name2) → DataConversion`,
stored in the global `DataConversion.registered_conversions`. A conversion
holds a `method(origin, **kwargs)` and an optional `condition(origin) -> bool`.
`applies(origin)` checks the source type name and the condition.

You can declare a conversion in three ways:

```python
@DataObject.register_type()
@IdentityConversion.enable_to("pandas_data_frame")                    # 1. class decorator
@ChainConversion.enable_to("numpy_array", through="pandas_data_frame")
class CSVFile(PandasDataFrameBase):
    type_name = "csv"

    @DataConversion.condition(lambda x: x.ndim <= 2)                  # optional guard
    def __to_text__(self, **kwargs): ...                              # 2. magic method

    @classmethod
    def __from_numpy_array__(cls, origin, **kwargs): ...              # 2'. reverse direction

DataConversion.register("a", "b")(func)                               # 3. explicit
```

Magic methods are found by `discover()` when the class is registered. It looks
for `__to_<type_name>__` and `__from_<type_name>__` among all attributes,
inherited ones included. The `enable_to`/`enable_from` decorators must sit
*below* `register_type` (that is, run before it). The `DataConversion`
subclasses provide ready-made strategies:

| Class | Strategy |
|-------|----------|
| `IdentityConversion` | Same `inner_data`, new wrapper type (e.g. `csv → pandas_data_frame`). |
| `ConstructorConversion` | `type2.real_type(origin.inner_data)`. |
| `MethodConversion` | `origin.inner_data.<method_name>(**kwargs)`. |
| `ChainConversion` | `origin.convert(through).convert(type2)`, with `pass_kwargs` routed to the second step. |

`obj.convert("type_name", **kw)` returns `obj` unchanged if it is already an
instance of the target class. Otherwise it looks up the exact
`(obj.type_name, target)` edge. Edges are never composed automatically:
multi-hop paths have to be declared explicitly with `ChainConversion`.
`boa-convert` lists `obj.allowed_conversions`.

---

## DataNode and DataTree

`DataNode` is a lazily loaded tree node:

- `parent`, `uri`, `title`, `full_title` (titles of all ancestors joined with `/`) and `node_type` (a display string).
- `children` is loaded on first access through the overridable `load_children()`,
  which calls `add_child()`. `reload_children()` clears the cache.
- `node[i]` / `node["title"]` index into the children.
- `data_object` defaults to `DataObject.from_uri(self.uri)`, or `None`.
  Trees whose nodes cannot be described by a URI alone override it.
  For example, `TableNode` asks its database tree for the right table type.
- `has_subtree()` / `subtree()` let a node be opened as the root of *another*
  tree. A file inside a directory tree can itself be an HDF5 or DuckDB tree,
  for instance. `has_subtree()` is true when some registered `DataTree`
  (other than the node's own class) accepts the node's URI.
- `walk(max_level=…)` yields `(level, in_subtree, node)` depth-first. It goes
  into children and, through `subtree()`, across tree boundaries. `boa-tree`
  is built on it.

`DataTree` is a `DataNode` that can be a root. Concrete trees subclass it,
implement `accepts_uri(uri)`, and register with `@DataTree.register_tree`,
which appends the class to `DataTree.registered_trees`. `boadata.tree(uri)`
(or `DataTree.from_uri`) constructs the matching tree. The usual pattern
is a node class plus a tree class that mixes it in:

```python
@DataTree.register_tree
class DirectoryTree(DirectoryNode, DataTree):
    @classmethod
    def accepts_uri(cls, uri):
        return uri and os.path.isdir(uri)
```

Built-in trees: file system, numpy `.npz`, HDF5, SQL (SQLAlchemy), DuckDB,
MATLAB, Excel, Google Cloud Storage.

---

## Adding a backend: checklist

1. `boadata/data/<fmt>_types.py`: subclass `DataObject` (or a base such as
   `PandasDataFrameBase`). Set `type_name` and `real_type`, and implement
   `accepts_uri` / `from_uri`. Add `__to_*__` methods or `enable_to` decorators.
   Finish with `@DataObject.register_type()` as the outermost decorator.
2. If the format is a container, add `boadata/trees/<fmt>.py` with node classes
   and a `@DataTree.register_tree` root that overrides `data_object` where needed.
3. Import both modules from the package `__init__`, inside `try/except ImportError`
   if they need an optional dependency.
4. Tests go in `tests/data/` and `tests/trees/`, using `pytest.importorskip` and `tmp_path`.
