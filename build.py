#!/usr/bin/env python3
"""HPL 框架构建入口。

Python 实现位于 ``scripts/src/hpl/``；本文件只保留命令行入口，便于：
    python build.py
    python build.py --no-check-types
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / 'scripts' / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hpl.cli import main  # noqa: E402  (依赖上面的路径注入)

if __name__ == '__main__':
    sys.exit(main())
