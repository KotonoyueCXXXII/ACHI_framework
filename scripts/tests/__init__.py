"""把 ``scripts/src`` 加入模块搜索路径，供测试导入 ``hpl`` 包。"""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
