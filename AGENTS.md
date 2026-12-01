# AGENTS.md

boadata – Python CLI tools and library for browsing, describing and converting
arbitrary data sources (CSV, HDF5, SQL, DuckDB, Excel, numpy, …).

## Setup & commands

- Package manager: `uv` (lockfile `uv.lock`). Install with extras as needed:
  `uv sync --all-extras`
- Tests: `uv run pytest` (or a single file, e.g. `uv run pytest tests/data/test_duckdb_types.py`)
- Lint/format: `uv run ruff check .` and `uv run ruff format .`; imports sorted with isort (black profile).
  `pre-commit run --all-files` runs everything.
- Type check: `uv run ty check` (config in `[tool.ty]` in `pyproject.toml`). Only `boadata/core` is clean and enforced by pre-commit; keep it at zero.
- CLI entry points (see `[project.scripts]`): `boa-describe`, `boa-tree`, `boa-cat`,
  `boa-convert`, `boa-table`.

## Layout

- `boadata/core/` – base abstractions: `DataObject` (+ type registry), `DataTree`/`DataNode`,
  `DataConversion`.
- `boadata/data/*_types.py` – concrete data object types, one module per format.
- `boadata/trees/` – browsable trees (file system, HDF5, SQL, DuckDB, …).
- `boadata/commands/` – CLI apps (typer/click, textual for `boa-table`).
- `tests/data/`, `tests/trees/` – pytest suites mirroring the package.

## Conventions

- New data type: subclass `DataObject` (or a mixin/base like `PandasDataFrameBase`),
  decorate with `@DataObject.register_type()`, implement `accepts_uri` / `from_uri`.
  Conversions are discovered automatically from `__to_<type_name>__` / `__from_<type_name>__` methods.
- New tree: subclass `DataTree` and decorate with `@DataTree.register_tree`.
- Register new modules in `boadata/data/__init__.py` / `boadata/trees/__init__.py`.
  Anything needing an optional dependency (see `[project.optional-dependencies]`)
  must be imported inside `try/except ImportError`.
- Tests for optional backends use `pytest.importorskip(...)` and build fixtures in `tmp_path`.
- Use `from __future__ import annotations`; Python >= 3.11.
- Narwhals is the intended direction for dataframe handling in new code.
