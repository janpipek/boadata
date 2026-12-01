0.5.0 (2026-12-01)
------------------
* native DuckDB support (``duckdb`` extra): tables, queries and a browsable tree
* SQL database tree restored on top of SQLAlchemy (any dialect, views, schemas)
* support for numpy ``.npy`` and ``.npz`` files
* feather support restored via pandas and pyarrow (``feather`` extra)
* ``boa-tree -i`` shows HDF5 dataset shape and dtype
* new exception hierarchy rooted in ``BoadataError`` (old exception names removed)
* removed pydataset, data.world and pydons (MATLAB 7.3 figures) integrations
* removed blinker dependency; lower bounds set for all direct dependencies
* fixes: ``DataNode.walk`` (duplicates, subtree levels), ``DataNode.__getitem__``,
  numpy to pandas series conversion, ``NumpyArray.mode`` with recent scipy,
  ``.size`` and ``.as_matrix``, tree constructors accepting ``uri``
* development: pytest suite, ty type checking (enforced for ``boadata/core``), AGENTS.md

0.4.2 (2025-09-23)
------------------
* improved boa-table for big tables
* switch to ruff

0.4.1 (2024-10-23)
------------------
* removed GUI altogether
* modern CLI using typer, rich and textual
* use uv for dependency resolution

0.3.14 (2020-02-11)
-------------------
* added (as default) clevercsv to parse CSVs
* added automatic support for TSVs

0.3.13 (2020-02-10)
-------------------
* removed dependency and functionality of odo
* added parquet data type
* Python dependency raised to 3.6

0.3.12 (2019-03-26)
-------------------
* added -p key=value parameter to command-line tools
* several bug fixes in CSV reading

0.3.11 (2019-01-23)
-------------------
* added DataFrame(-like) to SQL table conversion

0.3.10 (2019-01-15)
-------------------
* added boaconvert tool
* added sql query data type
* start using Python 3 syntax (no support for Python 2.7)

0.3.9 (2019-01-08)
------------------
* feather file format support
* bug fixes

0.3.8 (2017-07-28)
------------------
* data.world datasets support (dw://)

0.3.7 (2017-07-21)
------------------
* resample + interpolate
* Opera field map support

0.3.6 (2017-01-05)
------------------
* support HDF5 tables

0.3.5 (2016-03-02)
------------------
* selection of columns in plot view

0.3.4 (2016-02-24)
------------------
* boacat tool
* more options for plotting tools
* basic support for MATLAB new-format figs (needs pydons)
* drop support for Python 2.7

0.3.3 (2016-02-23)
------------------
* support more complicated input arguments (based on click)
* add support for field maps exported from COMSOL
* add support for MATLAB .fig files (to read x,y data)
* re-enable FieldView
* DataObject.evaluate()
* xarray data types
* and much more...
* enable .sql on DataFrames

0.3.2 (2016-02-19)
------------------
* enable numerical expressions in boaplot

0.3.1 (2016-02-16)
------------------
* bug fixes

0.3.0 (2016-02-16)
------------------
* Complete API redesign
* new command line utils

0.2.9 (2016-01-22)
------------------
* Simple quiver field view
* Read vector fields from CSV-like files

0.2.8 (2015-12-13)
------------------
* Various bug fixes
* Simple bokeh plot
* Better CSV import

0.2.7 (2015-09-20)
------------------
* Python 3 support (though many file readings are broken)

0.2.6 (2014-11-22)
------------------
* HTML representation for IPython

0.2.5 (2014-11-14)
------------------
* Open files from command line

0.2.4 (2014-10-30)
------------------
* Make less dependent on optional packages

0.2.3 (2014-10-29)
------------------
* Various bug fixes

0.2.2 (2014-10-26)
------------------
* Basic CSV support

0.2.1 (2014-10-23)
------------------
* Fix: required packages

0.2 (2014-10-22)
----------------
* Blinker dependency
* More detailed children add / remove process
* Selectable item list view
