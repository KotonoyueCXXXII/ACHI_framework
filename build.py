#!/usr/bin/env python3
"""HPL 框架唯一入口。

    python build.py            # 构建并检查
    python build.py check      # 只做静态检查
    python build.py test       # 运行框架自身测试

Python 实现位于 ``scripts/src/``；本文件只负责注入模块搜索路径并分发子命令。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / 'scripts'
SRC = SCRIPTS / 'src'
# 先 src 后 scripts：模块名（api / checks / lang…）优先命中框架实现
for path in (SCRIPTS, SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from cli import main  # noqa: E402  (依赖上面的路径注入)

if __name__ == '__main__':
    sys.exit(main())
