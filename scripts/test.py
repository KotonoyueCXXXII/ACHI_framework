#!/usr/bin/env python3
"""运行 HPL 框架的单元测试。

    python scripts/test.py
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
for path in (HERE / 'src', HERE):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

if __name__ == '__main__':
    suite = unittest.defaultTestLoader.discover(
        str(HERE / 'tests'), top_level_dir=str(HERE))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
