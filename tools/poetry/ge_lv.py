"""七律格律校验引擎。

检查项：
1. 句式匹配 — 每句第2/4/6/7位平仄是否符合 A/B/C/D 四种标准句式
2. 定式序列 — 8句的句式标签是否匹配四种法定模板之一
3. 押韵 — 所有 B/D 句末字是否同属一个平声韵部
4. 诗病 — 平头、上尾、孤平
"""

import json
import re

from tools.poetry.rhyme.loader import _parse, _char_map

# ── 七律句式定义（0-indexed，7字） ────────────────────────────
# A: 平平仄仄平平仄  B: 仄仄平平仄仄平
# C: 仄仄平平平仄仄  D: 平平仄仄仄平平
# C': 仄仄平平仄平仄（C的拗救变体，5/6字平仄互换，3/5字也变为严格位）
PATTERNS = {
    "A": {
        "tones": ["平", "平", "仄", "仄", "平", "平", "仄"],
        "strict": [1, 3, 5, 6],
    },
    "B": {
        "tones": ["仄", "仄", "平", "平", "仄", "仄", "平"],
        "strict": [1, 3, 5, 6],
    },
    "C": {
        "tones": ["仄", "仄", "平", "平", "平", "仄", "仄"],
        "strict": [1, 3, 5, 6],
    },
    "D": {
        "tones": ["平", "平", "仄", "仄", "仄", "平", "平"],
        "strict": [1, 3, 5, 6],
    },
    "C'": {
        "tones": ["仄", "仄", "平", "平", "仄", "平", "仄"],
        "strict": [1, 2, 3, 4, 5, 6],
        "display": "C拗",
    },
}

# 四种法定定式序列（C' 归入 C）
TEMPLATES = [
    ["D", "B", "C", "D", "A", "B", "C", "D"],
    ["A", "B", "C", "D", "A", "B", "C", "D"],
    ["B", "D", "A", "B", "C", "D", "A", "B"],
    ["C", "D", "A", "B", "C", "D", "A", "B"],
]

# 邻韵映射（用于首句借韵判断）
# 平声邻韵组：同一行内的韵部可通押
NEIGHBOR_RHYMES = [
    {"上平一东", "上平二冬"},
    {"上平四支", "上平五微", "上平八齐"},
    {"上平六鱼", "上平七虞"},
    {"上平九佳", "上平十灰"},
    {"上平十一真", "上平十二文", "上平十三元"},
    {"上平十四寒", "上平十五删", "下平一先"},
    {"下平二萧", "下平三肴", "下平四豪"},
    {"下平八庚", "下平九青", "下平十蒸"},
    {"下平十三覃", "下平十四盐", "下平十五咸"},
    {"上平三江", "下平七阳"},
]


def _normalize_pattern(name: str) -> str:
    """将拗变体归一为标准句式名，用于模板匹配。"""
    return "C" if name == "C'" else name


def _get_char_info(char: str) -> dict:
    """获取单字的平仄信息。

    Returns:
        {
            "char": 字符,
            "tones": [{"tone": "平"/"仄", "category": "上平一东"}, ...],
            "is_polyphonic": bool,
            "unknown": bool,
        }
    """
    entries = _char_map.get(char, [])
    if not entries:
        return {
            "char": char,
            "tones": [],
            "is_polyphonic": False,
            "unknown": True,
        }
    tones = [{"tone": e["tone"], "category": e["category"]} for e in entries]
    unique_tones = set(t["tone"] for t in tones)
    return {
        "char": char,
        "tones": tones,
        "is_polyphonic": len(unique_tones) > 1,
        "unknown": False,
    }


def _clean_poem(text: str) -> list[str]:
    """清洗诗文本，提取8句×7字。

    Returns list of 8 strings, each 7 characters.
    若格式不符则返回空列表。
    """
    # 去掉所有标点和空白，仅保留汉字
    cleaned = re.sub(r"[，,。、！？；：""''“”‘’（）()\s]+", "", text)
    # 按7字一句切分
    lines = [cleaned[i:i + 7] for i in range(0, len(cleaned), 7)]
    if len(lines) != 8 or any(len(l) != 7 for l in lines):
        return []
    return lines


def _resolve_tone(char_info: dict, expected: str | None = None) -> str:
    """将多音字解析为单一平仄值。

    Args:
        char_info: _get_char_info 的返回结果
        expected: 期望的平仄值（如从匹配的句式得知），用于消歧

    Returns:
        "平" / "仄" / "未知"
    """
    if char_info["unknown"]:
        return "未知"
    tones = char_info["tones"]
    unique = list(set(t["tone"] for t in tones))
    if len(unique) == 1:
        return unique[0]
    # 多音字：优先匹配 expected
    if expected and expected in unique:
        return expected
    return unique[0]  # 取第一个作为默认


def _match_line(line_chars: list[str], expect_rhyme: bool | None = None) -> dict:
    """将一行7字匹配到标准句式。

    Args:
        line_chars: 7个字符的列表
        expect_rhyme: True=该句应为押韵句(第7字平声), False=非押韵句(第7字仄声),
                      None=不限制（用于首句或独立测试）

    Returns:
        {
            "chars": [...],           # 每字的 char_info
            "resolved_tones": [...],  # 解析后的平仄（消歧后）
            "best_pattern": "A",      # 最佳匹配句式
            "pattern_tones": [...],   # 该句式的标准平仄
            "violations": [...],      # 严格位违规 {pos, char, expected, actual}
            "ambiguities": [...],     # 多音字消歧记录 {pos, char, picked, options}
        }
    """
    char_infos = [_get_char_info(ch) for ch in line_chars]

    # 根据第7字（韵脚位）的平仄缩小候选句式范围
    # 第7字若为平声 → 只能是 B 或 D（押韵句）；若为仄声 → 只能是 A、C 或 C'（非押韵句）
    # expect_rhyme 参数可覆盖多音字在第7位的歧义
    pos7_tones = set(t["tone"] for t in char_infos[6]["tones"])
    if expect_rhyme is True:
        candidates = ["B", "D"]
    elif expect_rhyme is False:
        candidates = ["A", "C", "C'"]
    elif pos7_tones == {"平"}:
        candidates = ["B", "D"]
    elif pos7_tones == {"仄"}:
        candidates = ["A", "C", "C'"]
    else:
        candidates = list(PATTERNS.keys())

    best_name = None
    best_pattern_tones = None
    best_penalty = 999
    best_violations = []
    best_ambiguities = []
    best_resolved = []

    for name in candidates:
        pat = PATTERNS[name]
        pattern_tones = pat["tones"]
        strict_pos = pat["strict"]
        violations = []
        ambiguities = []
        resolved = []
        penalty = 0

        for pos in range(7):
            info = char_infos[pos]
            expected = pattern_tones[pos]

            if pos in strict_pos:
                actual_tones = set(t["tone"] for t in info["tones"])
                if info["unknown"]:
                    resolved_tone = "未知"
                    penalty += 2  # 未知字惩罚高
                elif expected in actual_tones:
                    resolved_tone = expected
                    if info["is_polyphonic"]:
                        ambiguities.append({
                            "pos": pos + 1,
                            "char": info["char"],
                            "picked": expected,
                            "options": sorted(actual_tones),
                        })
                else:
                    resolved_tone = list(actual_tones)[0]
                    violations.append({
                        "pos": pos + 1,
                        "char": info["char"],
                        "expected": expected,
                        "actual": resolved_tone,
                    })
                    penalty += 1
            else:
                # 灵活位：仍记录但不扣分
                resolved_tone = _resolve_tone(info)

            resolved.append(resolved_tone)

        if penalty < best_penalty:
            best_penalty = penalty
            best_name = name
            best_pattern_tones = pattern_tones
            best_violations = violations
            best_ambiguities = ambiguities
            best_resolved = resolved

    return {
        "chars": [ci["char"] for ci in char_infos],
        "char_infos": char_infos,
        "resolved_tones": best_resolved,
        "best_pattern": best_name,
        "pattern_tones": best_pattern_tones,
        "violations": best_violations,
        "ambiguities": best_ambiguities,
    }


def _is_neighbor(cat1: str, cat2: str) -> bool:
    """检查两个韵部是否为邻韵。"""
    for group in NEIGHBOR_RHYMES:
        if cat1 in group and cat2 in group:
            return True
    return False


def _check_rhyme(line_matches: list[dict]) -> dict:
    """检查押韵：所有 B/D 句末字须同属一个平声韵部。

    首句若为 B/D 且使用邻韵（首句借韵），不算违规。
    """
    endings = []
    categories: set[str] = set()
    issues = []
    borrowed_rhyme = None  # 首句借韵信息

    for i, lm in enumerate(line_matches):
        pat = lm["best_pattern"]
        if pat not in ("B", "D"):
            continue
        last_char = lm["chars"][-1]
        last_info = lm["char_infos"][-1]

        ping_entries = [t for t in last_info["tones"] if t["tone"] == "平"]
        ending = {
            "line": i + 1,
            "char": last_char,
            "pattern": pat,
            "is_ping": len(ping_entries) > 0,
            "categories": [e["category"] for e in ping_entries],
        }
        endings.append(ending)

        if not ping_entries:
            if not last_info["unknown"]:
                issues.append(f"第{i+1}句末字'{last_char}'为仄声，应为平声韵脚")
            else:
                issues.append(f"第{i+1}句末字'{last_char}'不在平水韵中，无法判断")
        else:
            for e in ping_entries:
                categories.add(e["category"])

    rhyme_ok = len(categories) <= 1

    # 首句借韵检测：多个韵部时，检查是否首句使用了邻韵
    if len(categories) > 1 and endings:
        # 确定主韵部：取非首句的 B/D 句末字韵部
        main_cats = set()
        first_cats = set()
        for ending in endings:
            for cat in ending["categories"]:
                if ending["line"] == 1:
                    first_cats.add(cat)
                else:
                    main_cats.add(cat)

        # 若首句韵部与其他句不同但为邻韵 → 首句借韵
        if main_cats and first_cats and first_cats != main_cats:
            all_neighbors = all(
                _is_neighbor(fc, mc)
                for fc in first_cats
                for mc in main_cats
            )
            if all_neighbors:
                borrowed_rhyme = {
                    "first_line_categories": sorted(first_cats),
                    "main_categories": sorted(main_cats),
                    "description": f"首句借韵（{', '.join(sorted(first_cats))} 邻 {', '.join(sorted(main_cats))}），合规",
                }
                rhyme_ok = True
                # 移除原有韵部不一致的报错
                issues = [i for i in issues if "韵脚分属多个韵部" not in i]
            else:
                issues.append(f"韵脚分属多个韵部: {', '.join(sorted(categories))}")

    return {
        "endings": endings,
        "same_rhyme_group": rhyme_ok,
        "rhyme_groups": sorted(categories),
        "borrowed_rhyme": borrowed_rhyme,
        "issues": issues,
    }


def _check_violations(lines: list[str], line_matches: list[dict]) -> dict:
    """检查三大诗病：平头、上尾、孤平。"""
    ping_tou = []
    shang_wei = []
    gu_ping = []

    for i, lm in enumerate(line_matches):
        tones = lm["resolved_tones"]
        line_num = i + 1

        # 平头：连续4个平声字
        for j in range(4):
            segment = tones[j:j + 4]
            if all(t == "平" for t in segment) and "未知" not in segment:
                ping_tou.append({
                    "line": line_num,
                    "start_pos": j + 1,
                    "chars": lm["chars"][j:j + 4],
                })

        # 上尾：末尾3字全为仄声
        if len(tones) >= 3:
            tail = tones[-3:]
            if all(t == "仄" for t in tail) and "未知" not in tail:
                shang_wei.append({
                    "line": line_num,
                    "chars": lm["chars"][-3:],
                })

        # 孤平：句中无相邻平声字
        has_adjacent_ping = any(
            tones[j] == "平" and tones[j + 1] == "平"
            for j in range(len(tones) - 1)
        )
        # 需要所有字都已知才能判断
        all_known = "未知" not in tones
        if all_known and not has_adjacent_ping:
            gu_ping.append({
                "line": line_num,
                "chars": lm["chars"],
            })

    return {
        "ping_tou": ping_tou,
        "shang_wei": shang_wei,
        "gu_ping": gu_ping,
    }


def check_ge_lv(poem: str) -> str:
    """检查七律格律，返回结构化 JSON 分析结果。

    Args:
        poem: 七律诗全文（8句×7字），可含标点和换行

    Returns:
        JSON 字符串，包含逐句分析、押韵检查、诗病检测结果
    """
    _parse()

    lines = _clean_poem(poem)
    if not lines:
        return json.dumps({
            "error": True,
            "message": "无法解析诗作。请确保输入为8句×7字的七律格式。",
        }, ensure_ascii=False)

    # 逐句匹配句式
    line_matches = []
    for i, l in enumerate(lines):
        # 第2/4/6/8句（0-indexed: 1,3,5,7）必须押韵，第7字为平声
        # 第3/5/7句（0-indexed: 2,4,6）不押韵，第7字为仄声
        # 第1句（0-indexed: 0）可押可不押，不限制
        if i in (1, 3, 5, 7):
            expect_rhyme = True
        elif i in (2, 4, 6):
            expect_rhyme = False
        else:
            expect_rhyme = None
        line_matches.append(_match_line(list(l), expect_rhyme=expect_rhyme))
    matched_patterns = [lm["best_pattern"] for lm in line_matches]
    # 模板匹配时将 C' 归一化为 C
    normalized_patterns = [_normalize_pattern(p) for p in matched_patterns]

    # 定式序列检查
    template_match = normalized_patterns in TEMPLATES
    template_variants = []
    if not template_match:
        best_dist = 999
        best_template = None
        for tmpl in TEMPLATES:
            dist = sum(1 for a, b in zip(normalized_patterns, tmpl) if a != b)
            if dist < best_dist:
                best_dist = dist
                best_template = tmpl
        template_variants = [
            {
                "line": i + 1,
                "expected": best_template[i],
                "actual": matched_patterns[i],
            }
            for i in range(8)
            if best_template[i] != normalized_patterns[i]
        ]

    # 押韵检查
    rhyme = _check_rhyme(line_matches)

    # 诗病检查
    violations = _check_violations(lines, line_matches)

    # 汇总多音字警告
    all_ambiguities = []
    for i, lm in enumerate(line_matches):
        for amb in lm["ambiguities"]:
            amb["line"] = i + 1
            all_ambiguities.append(amb)

    # 汇总违规
    all_line_violations = []
    for i, lm in enumerate(line_matches):
        for v in lm["violations"]:
            v["line"] = i + 1
            all_line_violations.append(v)

    # 计分
    total_issues = (
        len(all_line_violations)
        + (0 if template_match else len(template_variants))
        + len(rhyme["issues"])
        + len(violations["ping_tou"])
        + len(violations["shang_wei"])
        + len(violations["gu_ping"])
    )

    result = {
        "poem_lines": ["".join(lm["chars"]) for lm in line_matches],
        "summary": {
            "total_issues": total_issues,
            "passed": total_issues == 0,
            "grade": "合规" if total_issues == 0 else f"发现 {total_issues} 处问题",
        },
        "line_analysis": [
            {
                "line": i + 1,
                "text": "".join(lm["chars"]),
                "pattern": lm["best_pattern"],
                "pattern_display": "".join(lm["pattern_tones"]),
                "resolved_tones": "".join(lm["resolved_tones"]),
                "violations": lm["violations"],
                "ambiguities": [
                    a for a in all_ambiguities if a.get("line") == i + 1
                ],
            }
            for i, lm in enumerate(line_matches)
        ],
        "template": {
            "match": template_match,
            "actual": " ".join(matched_patterns),
            "diffs": template_variants,
        },
        "rhyme": rhyme,
        "diseases": {
            "ping_tou": {
                "description": "平头：连续4个平声字",
                "violations": violations["ping_tou"],
            },
            "shang_wei": {
                "description": "上尾：末尾3字全为仄声",
                "violations": violations["shang_wei"],
            },
            "gu_ping": {
                "description": "孤平：句中无相邻平声字（无'平平'）",
                "violations": violations["gu_ping"],
            },
        },
        "warnings": {
            "polyphonic_chars": all_ambiguities,
            "unknown_chars": [
                {"line": i + 1, "pos": j + 1, "char": lm["chars"][j]}
                for i, lm in enumerate(line_matches)
                for j, ci in enumerate(lm["char_infos"])
                if ci["unknown"]
            ],
        },
    }

    return json.dumps(result, ensure_ascii=False, indent=2)
