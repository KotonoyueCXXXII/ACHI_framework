"""Achi 框架：把 HPL 源码（``.hpl``）编译为 Minecraft 服务端可执行的 ``install.mcfunction``。

对外的唯一入口是 console script ``achi``（``achi.cli.main:main``）。内部按职责分：
``lang`` 词法/语法/类型、``forms`` 表单 DSL、``build`` 构建管线、``checks``
静态检查、``paths`` 项目布局，``api`` / ``events`` 提供从文档生成的接口与事件目录。
"""

from __future__ import annotations

__version__ = '0.2.0'
