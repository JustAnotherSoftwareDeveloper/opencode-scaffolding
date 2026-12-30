"""Internal capability library for centralized OpenCode Python scripts.

Attaches a NullHandler to the top-level library logger so library modules never emit
unconfigured log output during CLI execution or library imports.
"""

from __future__ import annotations

import logging

logging.getLogger(__name__).addHandler(logging.NullHandler())
