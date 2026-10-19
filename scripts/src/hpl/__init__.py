"""HPL 框架实现包。

唯一入口是仓库根目录的 ``build.py``：

    python build.py            # 构建 install.mcfunction（含静态检查）
    python build.py check      # 只做静态检查
    python build.py test       # 运行测试

包内按职责分层：``paths`` / ``source`` 负责定位与解析，``text`` 负责
HPL 文本与指令层转义，``forms`` 负责表单 DSL，``lang`` 负责 HPL 语言前端，
``checks`` 负责静态检查，``builder`` 负责五步构建管线。
"""

from .errors import Diagnostic, SourceError

__all__ = ['Diagnostic', 'SourceError']
