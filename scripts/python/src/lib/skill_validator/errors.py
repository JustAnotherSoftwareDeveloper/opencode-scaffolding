"""Domain exception hierarchy for skill workspace validation and transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lib.errors import OpenCodeScriptError

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .diagnostics import Diagnostic


class SkillValidatorError(OpenCodeScriptError):
    """Base error for skill workspace validation and selected-path transport."""


class InvalidInputError(SkillValidatorError):
    """Raised when the effective root, skill selection, or require list is invalid."""


class SelectionError(SkillValidatorError):
    """Raised when a validated workspace produces no selectable document paths."""


class ValidationFailureError(SkillValidatorError):
    """Raised when canonical Python rules report one or more error diagnostics.

    Attributes:
        diagnostics: Tuple of error diagnostics that blocked selected-path emission.
    """

    def __init__(self, diagnostics: Sequence[Diagnostic]) -> None:
        """Store the error diagnostics that blocked stream emission.

        Args:
            diagnostics: Error diagnostics reported by the canonical rule engine.
        """
        self.diagnostics: tuple[Diagnostic, ...] = tuple(diagnostics)
        super().__init__("canonical skill rules reported errors")


class ProducerError(SkillValidatorError):
    """Raised when the selected-path stream cannot be written atomically."""
