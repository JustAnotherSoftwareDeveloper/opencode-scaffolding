"""Domain exceptions for JSON Schema loading and validation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lib.errors import OpenCodeScriptError

if TYPE_CHECKING:
    from pathlib import Path


class SchemaError(OpenCodeScriptError):
    """Raised when a JSON Schema file cannot be loaded or is malformed.

    Attributes:
        path: Optional schema file path associated with the error.
    """

    def __init__(self, message: str, *, path: Path | None = None) -> None:
        """Initialize a schema error.

        Args:
            message: Human-readable explanation of the schema error.
            path: Optional file path where the schema failure occurred.
        """
        super().__init__(message)
        self.path = path
