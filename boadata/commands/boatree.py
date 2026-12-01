import sys
from typing import Optional

import typer

from boadata import tree
from boadata.cli import dump_tree
from boadata.core import LoadError, UnsupportedTreeUriError

run_app = typer.Typer()


@run_app.command()
def main(
    uri: str,
    show_full_title: bool = typer.Option(False, "--show-full-title", "-t"),
    show_info: bool = typer.Option(False, "--show-info", "-i"),
    limit: Optional[int] = typer.Option(None, "--limit", "-l"),
    max_depth: Optional[int] = typer.Option(None, "--level", "-L"),
):
    import boadata.data  # noqa: F401

    # Flags taken from the `exa` tool
    try:
        the_tree = tree(uri)
    except UnsupportedTreeUriError:
        typer.secho(f"URI not understood: {uri}", fg="red", err=True)
        sys.exit(-1)
    except LoadError as exc:
        typer.secho(f"{exc} ({exc.__cause__!r})", fg="red", err=True)
        sys.exit(-1)
    else:
        dump_tree(
            the_tree,
            max_level=max_depth,
            limit=limit,
            show_info=show_info,
            show_full_title=show_full_title,
        )


if __name__ == "__main__":
    main()
