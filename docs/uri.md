# URIs

Every boadata entry point takes a **URI**: a single string that says where the
data is and, when needed, which part of it you want. The CLI tools
(`boa-describe`, `boa-cat`, `boa-table`, `boa-convert`, `boa-tree`) and the
library helpers `boadata.load(uri)` / `boadata.tree(uri)` all use the same strings.

A URI is not parsed by a central grammar. Each registered type decides for
itself whether it understands a string (`accepts_uri`) and how to open it
(`from_uri`); see [core-abstractions.md](core-abstractions.md). In practice
the URIs follow a few shared conventions, described below.

## Anatomy

```
[query@]<location>[::<inner path>]
```

| Part | Meaning | Examples |
|------|---------|----------|
| `<location>` | A file path, a directory, or a database URL. `~` is expanded for SQLite and DuckDB paths. | `data.csv`, `~/x.duckdb`, `postgresql://user@host/db` |
| `::<inner path>` | Selects something *inside* the location: a table, a sheet, a dataset, an array key. | `data.db::people`, `file.h5::group/dataset` |
| `query@` | Prefix meaning "run the SQL after `::` and use its result". | `query@data.db::SELECT * FROM people` |

`::` is the separator everywhere. For databases the URI is split at the
**last** `::` (so the database URL may itself contain `::`). For HDF5 it is
split at the **first** one.

Most types decide by file extension. Some also look at the file
(HDF5, Avro, COMSOL, Opera, SQLite/DuckDB existence checks), so the file has
to exist for these to match.

## Data objects vs. trees

The same location often works both as a **data object** (something you can
describe, print or convert) and as a **tree** (something you can browse with
`boa-tree`):

- `boa-tree data.db` lists the tables; `boa-cat data.db::people` prints one.
- `boa-tree data.npz` lists the arrays; `boa-cat data.npz::x` prints one.
- `boa-tree file.h5` shows groups and datasets; `boa-describe file.h5::grp/ds` describes one.

The URIs of tree nodes are valid data object URIs, so you can copy them from
`boa-tree --show-full-title` output.

## Resolution and `--type`

`DataObject.from_uri` tries the registered types **in registration order**
(the import order in `boadata/data/__init__.py`). The first type that accepts
the URI and loads it without an error wins. If none accept it you get
`UnsupportedDataUriError`; if some accept it but all fail, you get `LoadError`
with the individual errors attached.

To skip auto-detection, name the type explicitly:

```bash
boa-describe --type geant4_scoring scoring.txt
```

```python
boadata.load("scoring.txt", type="geant4_scoring")
```

This is also the only way to load types that never claim a URI on their own
(see *Explicit type only* below).

Loader options are passed with `--parameter key=value` on the CLI, or as
keyword arguments to `load()`.

For `boa-convert -o <output-uri>`, the output type is picked from the
allowed conversions of the input, using the first target type whose
`accepts_uri` matches the output URI, unless `--out-type` is given.

## Examples

### Files

| Format | Type name | URI examples | Notes |
|--------|-----------|--------------|-------|
| CSV / TSV | `csv` | `data.csv`, `data.tsv`, `data.csv.gz` | Case-insensitive extension. `.tsv` sets a tab separator. |
| JSON | `json` | `records.json` | A JSON array of objects or JSON Lines, flattened with `pandas.json_normalize`. |
| Plain text | `text` | `notes.txt` | |
| numpy | `numpy_array` | `array.npy`, `arrays.npz::x` | A bare `.npz` is accepted only if it holds exactly one array. |
| Parquet | `parquet` | `data.parquet`, `data.parquet.gz` | Extra: `feather` (pyarrow). |
| Feather | `feather` | `data.feather` | Extra: `feather` (pyarrow). |
| Avro | `avro` | `data.avro` | Content is checked too. Extra: `avro`. |
| Excel | `excel_sheet` | `book.xlsx::Sheet1`, `book.xls::Data` | The sheet name is required. Extra: `excel`. |
| HDF5 | `hdf5_dataset` | `file.h5::dataset`, `file.h5::group/dataset` | Any extension; the file must be HDF5. The path is relative to the root (no leading `/`). Extra: `h5py`. |
| MATLAB data | `matlab_data` | `file.mat::var`, `file.mat::struct/field` | |
| MATLAB figure | `matlab_fig_xy` | `plot.fig` | XY data from the figure. |
| Field table | `field_table` | `field.TABLE` | Case-sensitive extension. |
| COMSOL field export | `comsol_field` | `field.txt` | Detected by a `% Version ... COMSOL` header line. |
| Opera field export | `opera_field` | `field.txt` | Detected by its numbered header block. |

Registration order matters for overlapping URIs. `text` is registered after
`comsol_field` and `opera_field`, so a `.txt` field export loads as a field
map and any other `.txt` file as text.

### SQL databases (SQLAlchemy)

Any SQLAlchemy URL whose dialect is installed, or a plain path to a SQLite
file (`.db`, `.sqlite`, `.sqlite3`).

| What | Type name | URI examples |
|------|-----------|--------------|
| Whole database (tree) | – | `data.db`, `sqlite:///data.db`, `postgresql://user@host/db` |
| Table or view | `db_table` | `data.db::people`, `sqlite:///data.db::people`, `postgresql://user@host/db::public.people` |
| Query result | `db_query` | `query@data.db::SELECT name, age FROM people WHERE age > 30` |

`schema.table` is used only when no table with the literal dotted name exists.
Quote the URI in the shell when it contains spaces or `*`.

### DuckDB

Opened read-only with the native `duckdb` API (extra: `duckdb`). Plain paths
need a `.duckdb` or `.ddb` extension; `duckdb:///` URLs may have any.

| What | Type name | URI examples |
|------|-----------|--------------|
| Whole database (tree) | – | `data.duckdb`, `duckdb:///path/to/data.db` |
| Table or view | `duckdb_table` | `data.duckdb::events`, `data.duckdb::analytics.events` |
| Query result | `duckdb_query` | `query@data.duckdb::SELECT count(*) FROM events` |

### Trees only

| Tree | URI examples | Notes |
|------|--------------|-------|
| Directory | `.`, `/data/project` | Children are files and subdirectories (by path). |
| numpy archive | `arrays.npz` | Children are `arrays.npz::<key>`. |
| HDF5 file | `file.h5` | Groups and datasets. |
| Excel workbook | `book.xlsx` | One node per sheet. |
| MATLAB file | `file.mat`, `plot.fig` | |
| Google Cloud Storage | `gs://`, `gs://bucket`, `gs://bucket/prefix/` | All buckets / one bucket / a "folder" (trailing `/` required). Extra: `google-cloud`. |

### Explicit type only

These types do not detect URIs, so pass `--type` / `type=`:

| Type name | Example |
|-----------|---------|
| `geant4_scoring` | `boa-describe --type geant4_scoring scoring.txt` |

In-memory types (`pandas_data_frame`, `pandas_series`, `xarray_dataset`,
`xarray_data_array`, `xy_dataseries`, `histogram`, `scalar_field_map`,
`vector_field_map`, …) have no URI form. You get them through
`boadata.wrap(obj)` or by converting another object.

## Listing what is available

Types and trees register only if their optional dependency is installed. To
see what your environment supports:

```python
import boadata
from boadata.core import DataObject, DataTree

print(list(DataObject.registered_types))           # type names, in resolution order
print([t.__name__ for t in DataTree.registered_trees])
```
