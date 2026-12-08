"""Legacy ``validate-skill-meta`` compatibility projection.

The canonical metadata owner is :mod:`lib.skill_metadata` with
``skill-selection.schema.json``. The retained metadata adapter
(:mod:`lib.validate_skill_meta.core`) already applies that canonical package
and owns the legacy file parsing and result shape. This module is the thin
projection the switched command imports; it forwards to the single retained
implementation rather than copying it.

Compatibility promise for the retained entrypoint:

- one or many ``SKILL.md`` paths produce the same JSON object or list;
- text output keeps ``VALID``/``INVALID`` per path and the indented errors;
- exits remain ``0`` (all valid), ``1`` (any invalid), and ``2`` (bad input,
  supplied by Click).

Consumers:
  - :mod:`cli.validate_skill_meta`
"""

from __future__ import annotations

from lib.validate_skill_meta.core import validate_skill_file

__all__ = ["validate_skill_file"]
