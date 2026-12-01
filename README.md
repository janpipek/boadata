boadata
=======

(B)rowser (O)f (A)rbitrary Data – Python CLI tools and a library for browsing,
describing and converting arbitrary data sources.

Installation
------------

```bash
uv tool install boadata
# with optional backends
uv tool install "boadata[h5py,duckdb,excel,avro,google-cloud]"
```

CLI tools
---------
Run `<command> --help` to see the full list of options.

* `boa-describe <uri>` – show basic info about a data object
* `boa-tree <uri>` – list nodes in a data tree
* `boa-cat <uri>` – print a tabular representation of a data object
* `boa-convert <from+> <to>` – convert one data source into another
* `boa-table <uri>` – interactive tabular view of data (based on textual)

Concepts
--------
* **URI** – a string identifying a data source (file path, database URL, ...)
* **data object** – a wrapper around an underlying data structure
  (pandas / polars dataframe, numpy array, xarray, ...)
* **data tree** – a browsable structure whose nodes may be data objects
  (directories, HDF5 groups, database schemas, ...)
* **data conversion** – conversion between different data object types

Supported formats and sources
-----------------------------
* File system
* CSV / TSV (optionally gzipped)
* JSON, plain text
* numpy `.npy` / `.npz`
* xarray
* SQL databases via SQLAlchemy (tables and queries)
* Parquet, Feather
* MATLAB `.fig` files
* Geant4 scoring output, field maps (Opera, COMSOL)
* HDF5 (extra `h5py`)
* DuckDB (extra `duckdb`)
* Excel (extra `excel`)
* Avro (extra `avro`)
* Google Cloud Storage (extra `google-cloud`)

Requirements
------------
* Python 3.11+
* see `pyproject.toml` for dependencies and optional extras

Status
------
Alpha, in (slow) development.
