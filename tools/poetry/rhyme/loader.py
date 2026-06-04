"""平水韵解析与查询模块。

解析平水韵字谱文件，提供三种精确查询功能：
1. 查平仄：输入单字 → 返回平/仄
2. 查韵部：输入单字 → 返回所属具体韵部（如"上平三江"）
3. 查韵字：输入韵部名称 → 返回该韵部所有可用字
"""

import os
import re

_RHYME_FILE = os.path.join(os.path.dirname(__file__), "平水韵.md")

_PING_TYPES = {"上平", "下平"}
_ZE_TYPES = {"上声", "去声", "入声"}

# 字符 → [{tone, tone_detail, category, category_num}]
_char_map: dict[str, list[dict]] = {}

# 韵部全名 → [字列表]
_category_map: dict[str, list[str]] = {}


def _parse():
    """解析平水韵文件，构建查询映射。"""
    if _char_map:
        return

    with open(_RHYME_FILE, "r", encoding="utf-8") as f:
        text = f.read()

    blocks = text.strip().split("\n\n")

    for block in blocks:
        lines = block.strip().split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                continue
            match = re.match(r"(.+?)[：:](.+)", line)
            if not match:
                continue
            category_full = match.group(1).strip()
            chars_str = match.group(2).strip()

            for tone_detail in _PING_TYPES | _ZE_TYPES:
                if category_full.startswith(tone_detail):
                    category_num = category_full[len(tone_detail):]
                    break
            else:
                tone_detail = ""
                category_num = category_full

            tone = "平" if tone_detail in _PING_TYPES else "仄"

            chars = list(chars_str)
            _category_map[category_full] = chars

            for ch in chars:
                entry = {
                    "tone": tone,
                    "tone_detail": tone_detail,
                    "category": category_full,
                    "category_num": category_num,
                }
                if ch not in _char_map:
                    _char_map[ch] = []
                _char_map[ch].append(entry)


def check_tone(char: str) -> str:
    """查单个汉字的平仄。"""
    _parse()
    entries = _char_map.get(char)
    if not entries:
        return "未知"
    tones = set(e["tone"] for e in entries)
    if len(tones) == 1:
        return next(iter(tones))
    return f"多音字: {'/'.join(tones)}（{'; '.join(e['category'] for e in entries)}）"


def get_category(char: str) -> str:
    """查单字所属的韵部。"""
    _parse()
    entries = _char_map.get(char)
    if not entries:
        return "未知"
    lines = []
    for e in entries:
        lines.append(f"{e['category']}（{e['tone']}声）")
    return "\n".join(lines)


def get_chars_by_category(category: str) -> str:
    """查指定韵部的所有可用字。支持模糊匹配。"""
    _parse()
    if category in _category_map:
        chars = _category_map[category]
        return f"{category}（共{len(chars)}字）：{' '.join(chars)}"

    matches = []
    for full_name in _category_map:
        if category in full_name:
            chars = _category_map[full_name]
            matches.append(f"{full_name}（共{len(chars)}字）：{' '.join(chars)}")

    if matches:
        return "\n".join(matches)
    return f"未找到韵部：{category}"


def list_all_categories() -> str:
    """列出所有韵部名称及字数统计，按声调分组。"""
    _parse()
    groups = {"上平": [], "下平": [], "上声": [], "去声": [], "入声": []}
    for full_name, chars in _category_map.items():
        for group_name in groups:
            if full_name.startswith(group_name):
                groups[group_name].append((full_name, len(chars)))
                break

    lines = []
    for group_name in ["上平", "下平", "上声", "去声", "入声"]:
        items = groups[group_name]
        if not items:
            continue
        lines.append(f"【{group_name}】")
        for full_name, count in items:
            lines.append(f"  {full_name}：{count}字")
    return "\n".join(lines)


def lookup_rhyme(query: str) -> str:
    """统一查询入口：自动判断查询类型。

    - 单字 → 查平仄 + 所属韵部
    - 韵部名（如"三江"、"上平三江"）→ 查该韵部所有字
    - "all" / "全部" → 列出所有韵部
    """
    _parse()
    query = query.strip()
    if not query:
        return "请输入要查询的字或韵部名称。"

    if query in ("all", "全部", "所有", "列表"):
        return list_all_categories()

    # 单字优先：只要在字谱中，优先当作字查询
    is_single_char = len(query) == 1 and ord(query) > 127
    if is_single_char:
        entries = _char_map.get(query)
        if entries:
            lines = [f"「{query}」的查询结果："]
            for e in entries:
                lines.append(f"  平仄：{e['tone']}声（{e['tone_detail']}）")
                lines.append(f"  韵部：{e['category']}")
                if len(entries) > 1:
                    lines.append("  ---")
            return "\n".join(lines).rstrip("  ---\n")
        else:
            return f"「{query}」不在平水韵字谱中。"

    # 精确韵部名
    if query in _category_map:
        return get_chars_by_category(query)

    # 模糊韵部名
    if any(query in name for name in _category_map):
        return get_chars_by_category(query)

    return f"无法识别查询：{query}"
