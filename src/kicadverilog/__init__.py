"""Convert KiCad netlists to Verilog."""

from .cli import main
from .converter import convert

__all__ = ["main", "convert"]
