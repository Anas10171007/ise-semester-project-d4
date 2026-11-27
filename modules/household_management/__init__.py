"""Household Management domain module (Slice 01 scaffold)."""

from pathlib import Path

from modules import _load_published_interface

interface = _load_published_interface(__name__, Path(__file__).resolve().parent)

__all__ = ["interface"]
