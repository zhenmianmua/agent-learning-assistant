"""古诗写作补充规则工具。

lookup_qi_ta() — 返回格律/章法/对仗之外的补充规则全文
"""

import os

_RULES_DIR = os.path.join(os.path.dirname(__file__), "rules")


def lookup_qi_ta() -> str:
    """返回古诗写作补充规则全文，含重字、生造、实词、虚词、典故、变化、特殊技巧"""
    path = os.path.join(_RULES_DIR, "其它.md")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "错误：补充规则文件未找到。"
