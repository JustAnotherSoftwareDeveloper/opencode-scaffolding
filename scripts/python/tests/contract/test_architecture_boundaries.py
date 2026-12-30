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


def _parse_init_exports(init_file: Path) -> tuple[frozenset[str], frozenset[str]]:
    if not init_file.exists():
        return frozenset(), frozenset()
    tree = ast.parse(init_file.read_text(encoding="utf-8"), filename=str(init_file))
    all_names: set[str] = set()
    bare_module_exports: set[str] = set()
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "__all__"
                for target in node.targets
            )
            and isinstance(node.value, (ast.List, ast.Tuple))
        ):
            all_names.update(
                elt.value
                for elt in node.value.elts
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
            )
        elif (
            isinstance(node, ast.ImportFrom) and node.level > 0 and node.module is None
        ):
            bare_module_exports.update(
                alias.asname or alias.name for alias in node.names
            )
    return frozenset(all_names), frozenset(bare_module_exports)


def _lib_private_submodules() -> dict[str, frozenset[str]]:
    private: dict[str, frozenset[str]] = {}
    for entry in sorted(LIB_ROOT.iterdir()):
        if not entry.is_dir() or entry.name.startswith("__"):
            continue
        stems = {
            py_file.stem for py_file in entry.glob("*.py") if py_file.stem != "__init__"
        }
        stems.update(
            child.name
            for child in entry.iterdir()
            if child.is_dir()
            and not child.name.startswith("__")
            and (child / "__init__.py").exists()
        )
        all_names, bare_module_exports = _parse_init_exports(entry / "__init__.py")
        non_module_exports = all_names - bare_module_exports
        private[f"lib.{entry.name}"] = frozenset(stems - non_module_exports)
    return private


def _resolve_relative_parts(
    py_file: Path,
    base_root: Path,
    node: ast.ImportFrom,
) -> tuple[list[str] | None, str | None]:
    pkg_parts = list(py_file.relative_to(base_root).parent.parts)
    up = node.level - 1
    if up > len(pkg_parts):
        return None, (
            f"{py_file}:{node.lineno}: relative import escapes {base_root.name}/"
        )
    anchor = pkg_parts[: len(pkg_parts) - up]
    if node.module:
        return [*anchor, *node.module.split(".")], None
    return anchor, None


def _expand_import_from(
    py_file: Path,
    base_root: Path,
    node: ast.ImportFrom,
    private_submods: dict[str, frozenset[str]],
) -> tuple[list[str], list[str]]:
    if node.level > 0:
        parts, error = _resolve_relative_parts(py_file, base_root, node)
        if error is not None or parts is None:
            return [], [error] if error is not None else []
        module = ".".join(parts)
        if node.module is None:
            return [
                f"{module}.{alias.name}" if module else alias.name
                for alias in node.names
                if alias.name != "*"
            ], []
    else:
        module = node.module or ""
        if not module:
            return [], []

    targets = [module]
    submods = private_submods.get(module)
    if submods:
        targets.extend(
            f"{module}.{alias.name}" for alias in node.names if alias.name in submods
        )
    return targets, []


def _iter_imported_modules(
    tree: ast.AST,
    *,
    py_file: Path,
    base_root: Path,
    private_submods: dict[str, frozenset[str]],
) -> tuple[list[str], list[str]]:
    modules: list[str] = []
    violations: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            targets, node_violations = _expand_import_from(
                py_file, base_root, node, private_submods
            )
            modules.extend(targets)
            violations.extend(node_violations)
    return modules, violations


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
    private_submods = _lib_private_submodules()
    violations: list[str] = []
    for py_file in sorted(SRC_ROOT.rglob("*.py")):
        owner = _package_key(py_file)
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        targets, import_violations = _iter_imported_modules(
            tree,
            py_file=py_file,
            base_root=SRC_ROOT,
            private_submods=private_submods,
        )
        violations.extend(import_violations)
        for target in targets:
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
    private_submods = _lib_private_submodules()
    violations: list[str] = []
    for py_file in sorted(TESTS_ROOT.rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        targets, import_violations = _iter_imported_modules(
            tree,
            py_file=py_file,
            base_root=TESTS_ROOT,
            private_submods=private_submods,
        )
        violations.extend(import_violations)
        violations.extend(
            f"{py_file}: test must import package facade, not {target}"
            for target in targets
            if target.startswith("lib.") and target.count(".") > 1
        )
    assert violations == [], "\n".join(violations)


def test_boundary_guard_catches_relative_and_submodule_imports() -> None:
    """Verify relative cross-package and submodule-attribute imports are caught."""
    private_submods = _lib_private_submodules()
    src_file = LIB_ROOT / "fs" / "io.py"
    test_file = TESTS_ROOT / "unit" / "test_probe.py"

    blocked_src_snippets = (
        "from ..skill_catalog.scanner import scan\n",
        "from ..skill_catalog import scanner\n",
        "from .. import skill_catalog\n",
        "from ...cli import runtime\n",
        "from ....escape import bad\n",
    )
    for snippet in blocked_src_snippets:
        targets, import_violations = _iter_imported_modules(
            ast.parse(snippet),
            py_file=src_file,
            base_root=SRC_ROOT,
            private_submods=private_submods,
        )
        found = list(import_violations)
        for target in targets:
            found.extend(_check_import_target(src_file, "lib.fs", target))
        assert found, f"Expected violation for {snippet!r}"

    allowed_src_snippets = (
        "from .errors import FileReadError\n",
        "from ..errors import OpenCodeScriptError\n",
    )
    for snippet in allowed_src_snippets:
        targets, import_violations = _iter_imported_modules(
            ast.parse(snippet),
            py_file=src_file,
            base_root=SRC_ROOT,
            private_submods=private_submods,
        )
        found = list(import_violations)
        for target in targets:
            found.extend(_check_import_target(src_file, "lib.fs", target))
        assert found == [], f"Unexpected violation for {snippet!r}: {found}"

    blocked_test_snippets = (
        "from lib.task_packets import schema\n",
        "from lib.skill_catalog import scanner\n",
    )
    for snippet in blocked_test_snippets:
        targets, _ = _iter_imported_modules(
            ast.parse(snippet),
            py_file=test_file,
            base_root=TESTS_ROOT,
            private_submods=private_submods,
        )
        assert any(t.startswith("lib.") and t.count(".") > 1 for t in targets), snippet

    allowed_test_targets, allowed_test_violations = _iter_imported_modules(
        ast.parse("from lib.task_packets import validate\n"),
        py_file=test_file,
        base_root=TESTS_ROOT,
        private_submods=private_submods,
    )
    assert allowed_test_violations == []
    assert not any(
        t.startswith("lib.") and t.count(".") > 1 for t in allowed_test_targets
    )
