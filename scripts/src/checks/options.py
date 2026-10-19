"""静态检查的开关。

元数据与表单文档检查始终运行；引用、语法、API 与类型检查可独立关闭，
便于在改造期临时降噪。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CheckOptions:
    func_refs: bool = True
    form_refs: bool = True
    syntax: bool = True
    api: bool = True
    types: bool = True
