"""Command-line interface for KiCad netlist conversion."""

import io
import logging
from pathlib import Path

import click
from pyparsing import ParseBaseException

from .converter import convert


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.option(
    "--input-file",
    "-i",
    required=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="KiCad S-expression netlist (.net) to convert.",
)
@click.option(
    "--output-file",
    "-o",
    type=click.Path(dir_okay=False, path_type=Path),
    help="Write Verilog to this file; defaults to stdout.",
)
@click.option(
    "--module-name",
    "-m",
    help="Top-level module name; defaults to the output or input filename stem.",
)
def main(input_file: Path, output_file: Path | None, module_name: str | None) -> None:
    """Convert an exported KiCad netlist into Verilog."""
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    if output_file and input_file.resolve() == output_file.resolve():
        raise click.ClickException("Input and output must be different files.")
    # Finish conversion before opening the output so bad input preserves existing files.
    result = io.StringIO()
    try:
        with input_file.open(encoding="utf-8-sig") as source:
            convert(source, result, module_name or (output_file or input_file).stem)
        if output_file:
            output_file.write_text(result.getvalue(), encoding="utf-8")
        else:
            click.echo(result.getvalue(), nl=False)
    except ParseBaseException as exc:
        raise click.ClickException(
            f"Unable to parse {input_file} as a KiCad netlist: line {exc.lineno}, column {exc.col}: {exc.line.strip()}"
        ) from exc
    except (OSError, UnicodeError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc
