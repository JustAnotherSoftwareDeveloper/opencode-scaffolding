"""Skill validation package.

The canonical rule engine lives in :mod:`lib.skill_validator.canonical`. The
retained ``validate-skill-md`` compatibility projection lives in
:mod:`lib.skill_validator.canonical.projection`.

The former aggregate engine (``checks``, ``registry``, ``skill_md`` and their
``helpers`` support module) and its ``skill-validator`` entrypoint are retired.
Import the canonical package directly; no aggregate names are re-exported here.
"""
