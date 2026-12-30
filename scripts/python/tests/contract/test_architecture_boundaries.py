"""AST architecture guard enforcing acyclic, zero-shared src/lib/ and test facades."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract

SRC_ROOT = Path(__file__).resolve().parents[2] / "src"
LIB_ROOT = SRC_ROOT / "lib"
CLI_ROOT = SRC_ROOT / "cli"
TESTS_ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_GRAB_BAG_NAMES = frozenset({"shared", "utils", "helpers", "common"})

# Directed acyclic dependency matrix between internal src/ packages.
ALLOWED_INTERNAL_DEPS: dict[str, frozenset[str]] = {
    "lib": frozenset(),
    "lib.errors": frozenset(),
    "lib.fs": frozenset({"lib.errors"}),
    "lib.markdown": frozenset({"lib.errors"}),
    "lib.json_schema": frozenset({"lib.errors"}),
    "lib.skill_metadata": frozenset(
        {"lib.errors", "lib.fs", "lib.markdown", "lib.json_schema"}
    ),
    "lib.task_packets": frozenset({"lib.errors", "lib.fs", "lib.json_schema"}),
    "lib.skill_catalog": frozenset(
        {"lib.errors", "lib.fs", "lib.markdown", "lib.skill_metadata"}
    ),
    "lib.skill_validator": frozenset(
        {"lib.errors", "lib.fs", "lib.markdown", "lib.skill_metadata"}
    ),
    "lib.plan_audit": frozenset(
        {
            "lib.errors",
            "lib.fs",
            "lib.markdown",
            "lib.skill_catalog",
            "lib.task_packets",
        }
    ),
    "cli": frozenset({"cli.runtime"}),
}

# Restrict third-party parsers/frameworks to their owning boundaries.
ONLY_YAML_PACKAGES = frozenset({"lib.markdown"})
ONLY_JSONSCHEMA_PACKAGES = frozenset({"lib.json_schema"})
ONLY_CLICK_PACKAGES = frozenset({"cli"})


def _package_key(py_file: Path) -> str:
    rel = py_file.relative_to(SRC_ROOT)
    parts = rel.parts
    if parts[0] == "cli":
        return "cli"
    if len(parts) == 2:
        if parts[1] == "__init__.py":
            return "lib"
        return f"lib.{py_file.stem}"
    return f"lib.{parts[1]}"


def _iter_imported_modules(tree: ast.AST) -> list[str]:
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.append(node.module)
    return modules


def test_no_grab_bag_packages_exist_under_src_lib() -> None:
    found = [
        entry.name
        for entry in LIB_ROOT.iterdir()
        if entry.stem in FORBIDDEN_GRAB_BAG_NAMES
        or entry.name in FORBIDDEN_GRAB_BAG_NAMES
    ]
    assert found == [], f"Forbidden grab-bag packages under src/lib/: {found}"


_RESTRICTED_THIRD_PARTY: dict[str, frozenset[str]] = {
    "yaml": ONLY_YAML_PACKAGES,
    "jsonschema": ONLY_JSONSCHEMA_PACKAGES,
    "click": ONLY_CLICK_PACKAGES,
}


def _check_import_target(py_file: Path, owner: str, target: str) -> list[str]:
    top = target.split(".", 1)[0]
    violations: list[str] = []
    allowed_owners = _RESTRICTED_THIRD_PARTY.get(top)
    if allowed_owners is not None and owner not in allowed_owners:
        violations.append(f"{py_file}: forbidden {top} import in {owner}")
    if top not in {"lib", "cli"}:
        return violations
    if owner == "cli":
        if target.startswith("lib.") and target.count(".") > 1:
            violations.append(
                f"{py_file}: CLI must import package facade, not {target}"
            )
        return violations
    if top == "cli":
        violations.append(f"{py_file}: lib module must not import {target}")
        return violations
    target_parts = target.split(".")
    target_pkg = ".".join(target_parts[:2]) if len(target_parts) >= 2 else "lib"
    if target_pkg == owner:
        return violations
    if len(target_parts) > 2:
        violations.append(
            f"{py_file}: cross-package import must use facade, not {target}"
        )
    if target_pkg not in ALLOWED_INTERNAL_DEPS.get(owner, frozenset()):
        violations.append(
            f"{py_file}: {owner} is not allowed to depend on {target_pkg}"
        )
    return violations


def test_internal_imports_respect_acyclic_layer_matrix_and_facades() -> None:
    violations: list[str] = []
    for py_file in sorted(SRC_ROOT.rglob("*.py")):
        owner = _package_key(py_file)
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for target in _iter_imported_modules(tree):
            violations.extend(_check_import_target(py_file, owner, target))

    assert violations == [], "\n".join(violations)


def test_src_lib_never_raises_system_exit_or_calls_print() -> None:
    violations: list[str] = []
    for py_file in sorted(LIB_ROOT.rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        violations.extend(
            f"{py_file}:{node.lineno}: forbidden {node.func.id}() in src/lib/"
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in {"print", "SystemExit"}
        )
    assert violations == [], "\n".join(violations)


def test_tests_import_only_lib_package_facades() -> None:
    """Enforce facade-only ``lib.<pkg>`` imports across ``tests/``."""
    violations: list[str] = []
    for py_file in sorted(TESTS_ROOT.rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        violations.extend(
            f"{py_file}: test must import package facade, not {target}"
            for target in _iter_imported_modules(tree)
            if target.startswith("lib.") and target.count(".") > 1
        )
    assert violations == [], "\n".join(violations)
