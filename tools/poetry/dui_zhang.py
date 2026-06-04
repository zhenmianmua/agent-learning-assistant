"""七律对仗辅助工具。

lookup_dui_zhang() — 返回对仗规则全文（含总体要求、典型对仗方式分类及示例）
"""

import os

_RULES_DIR = os.path.join(os.path.dirname(__file__), "rules")


def lookup_dui_zhang() -> str:
    """返回古诗对仗完整规则，含总体要求、典型对仗方式分类及示例"""
    path = os.path.join(_RULES_DIR, "对仗.md")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "错误：对仗规则文件未找到。"
