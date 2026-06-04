import os

_RULES_DIR = os.path.join(os.path.dirname(__file__), "rules")


def lookup_zhang_fa() -> str:
    """返回古诗章法（谋篇布局）完整规则，含篇章结构和内容布局两大类"""
    path = os.path.join(_RULES_DIR, "章法.md")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "错误：章法规则文件未找到。"
