"""Desktop application entry point.

The legacy Tk implementation has been replaced by the Qt Quick frontend.
The collection, diagnostics, history and reporting services remain shared.
"""
from hwdiag.qt_app import run_app

__all__ = ["run_app"]
