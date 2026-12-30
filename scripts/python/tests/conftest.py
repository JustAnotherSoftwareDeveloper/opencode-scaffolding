"""Shared pytest configuration, marker enforcement, and fixtures for scripts/python."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from click.testing import CliRunner

pytest.register_assert_rewrite("tests.helpers")

if TYPE_CHECKING:
    from pathlib import Path

_CLASSIFICATION_MARKERS = frozenset({"unit", "integration", "contract"})


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Reject any test missing a single unit/integration/contract classification."""
    errors: list[str] = []
    for item in items:
        found = sorted(
            name
            for name in _CLASSIFICATION_MARKERS
            if item.get_closest_marker(name) is not None
        )
        if not found:
            errors.append(
                f"{item.nodeid}: missing @pytest.mark.unit, "
                "@pytest.mark.integration, or @pytest.mark.contract"
            )
        elif len(found) > 1:
            joined = ", ".join(found)
            errors.append(
                f"{item.nodeid}: multiple classification markers ({joined}); "
                "assign exactly one"
            )
    if errors:
        raise pytest.UsageError("\n".join(errors))


@pytest.fixture
def runner() -> CliRunner:
    """Provide an isolated Click CliRunner with separated stdout and stderr."""
    return CliRunner()


@pytest.fixture
def sample_text(tmp_path: Path) -> Path:
    """Provide a temporary UTF-8 sample text file for filesystem tests."""
    path = tmp_path / "sample.txt"
    path.write_text("alpha\nbeta\ngamma\n", encoding="utf-8")
    return path


@pytest.fixture
def empty_file(tmp_path: Path) -> Path:
    """Provide an empty temporary file for boundary tests."""
    path = tmp_path / "empty.txt"
    path.write_text("", encoding="utf-8")
    return path
