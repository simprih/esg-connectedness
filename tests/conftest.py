"""Tests of the Python scripts on small examples whose result is known. No licensed data is needed."""

import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))


@pytest.fixture(scope="session")
def script():
    """Load a numbered script as a module: its name starts with a digit, so an import statement cannot."""
    return importlib.import_module
