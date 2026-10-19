#!/usr/bin/env python3
"""HPL 框架静态检查入口。

Python 实现位于 ``scripts/src/hpl/``；本文件只负责注入模块搜索路径并调用 CLI。
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hpl.cli import check_main  # noqa: E402  (依赖上面的路径注入)

if __name__ == '__main__':
    sys.exit(check_main())
