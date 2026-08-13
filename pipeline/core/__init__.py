"""Core subpackage providing the fundamental data structures for the pipeline.

Export key types and the main DataTable class for external use.
"""

from pipeline.core.types import DataType, Column, Schema
from pipeline.core.datatable import DataTable

__all__ = ["DataType", "Column", "Schema", "DataTable"]
