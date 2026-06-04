"""格律校验引擎测试"""

import sys
import os
import json

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from tools.poetry.ge_lv import check_ge_lv, _clean_poem, _match_line, _get_char_info
from tools.poetry.rhyme.loader import _parse


# ── 杜甫《登高》（经典七律，应基本合规）────────────────────
DUFU_DENGGAO = """
清秋幕府井梧寒，独宿江城蜡炬残。
永夜角声悲自语，中天月色好谁看。    
风尘荏苒音书绝，关塞萧条行路难。
已忍伶俜十年事，强移栖息一枝安。
"""


def test_clean_poem():
    lines = _clean_poem(DUFU_DENGGAO)
    assert len(lines) == 8, f"应有8句，实际: {len(lines)}"
    assert all(len(l) == 7 for l in lines), "每句应为7字"
    print(f"  PASS: 解析出8句×7字")


def test_char_info():
    _parse()
    info = _get_char_info("风")
    assert not info["unknown"], "风应在字谱中"
    assert info["tones"][0]["tone"] == "平", "风应为平声"
    print(f"  PASS: 单字平仄查询正常")


def test_match_line():
    line = list("风急天高猿啸哀")
    result = _match_line(line)
    assert result["best_pattern"] in ("A", "B", "C", "D"), f"应匹配到句式，实际: {result['best_pattern']}"
    assert len(result["resolved_tones"]) == 7, "应有7个平仄值"
    print(f"  PASS: 句式匹配 → {result['best_pattern']} {''.join(result['pattern_tones'])}")


def test_denggao():
    """杜甫《登高》整体检查"""
    result = json.loads(check_ge_lv(DUFU_DENGGAO))
    assert "error" not in result, f"不应报错: {result}"

    print(f"  句式序列: {result['template']['actual']}")
    print(f"  模板匹配: {result['template']['match']}")
    print(f"  押韵一致: {result['rhyme']['same_rhyme_group']}")
    print(f"  韵部: {result['rhyme']['rhyme_groups']}")

    for la in result["line_analysis"]:
        v_str = ""
        if la["violations"]:
            v_str = f"  !! 违规: {la['violations']}"
        print(f"  第{la['line']}句: {la['text']} → {la['pattern']} {la['pattern_display']}{v_str}")

    diseases = result["diseases"]
    print(f"  平头: {len(diseases['ping_tou']['violations'])}处")
    print(f"  上尾: {len(diseases['shang_wei']['violations'])}处")
    print(f"  孤平: {len(diseases['gu_ping']['violations'])}处")
    print(f"  总结: {result['summary']['grade']}")

    # 《登高》应该基本合规（允许少数灵活位差异）
    # 不做硬断言，因为需要人工判断，但不应大量违规
    assert result["summary"]["total_issues"] < 8, f"《登高》不应有大量问题: {result['summary']['total_issues']}"
    print("  PASS: 《登高》基本合规")


def test_broken_poem():
    """故意违规的诗应被检测出来"""
    # 8句全用同一平仄（全平），应有大量违规
    broken = """
        平平平平平平平
        平平平平平平平
        平平平平平平平
        平平平平平平平
        平平平平平平平
        平平平平平平平
        平平平平平平平
        平平平平平平平
        """
    result = json.loads(check_ge_lv(broken))
    assert result["summary"]["total_issues"] > 0, "全平诗应有大量问题"

    # 应检测出平头
    ping_tou_count = len(result["diseases"]["ping_tou"]["violations"])
    assert ping_tou_count > 0, f"全平诗应检出平头，实际: {ping_tou_count}"

    # 应检测出孤平（全平没有"平平"对）—— 等等，全平的话每一对相邻都是平平，所以不会检测出孤平
    # 孤平是"没有相邻平声"，全平其实是满平，有大量相邻平声
    print(f"  全平诗问题数: {result['summary']['total_issues']}")
    print(f"  平头: {ping_tou_count}处")
    print(f"  上尾: {len(result['diseases']['shang_wei']['violations'])}处")
    print(f"  孤平: {len(result['diseases']['gu_ping']['violations'])}处")
    print("  PASS: 违规检测生效")


def test_gu_ping():
    """孤平检测：构造一句无相邻平声的句子"""
    # "仄仄仄仄仄仄仄" 全仄，没有相邻平声 → 孤平
    result = json.loads(check_ge_lv(
        """
        仄仄仄仄仄仄仄
        仄仄仄仄仄仄仄
        仄仄仄仄仄仄仄
        仄仄仄仄仄仄仄
        仄仄仄仄仄仄仄
        仄仄仄仄仄仄仄
        仄仄仄仄仄仄仄
        仄仄仄仄仄仄仄
        """
    ))
    gu_ping_count = len(result["diseases"]["gu_ping"]["violations"])
    assert gu_ping_count == 8, f"全仄诗应8句全孤平，实际: {gu_ping_count}"
    print(f"  PASS: 孤平检测正确 → {gu_ping_count}句")


def test_borrowed_rhyme():
    """首句借韵：首句用邻韵应被识别为合规"""
    # 构造一首主韵为上平一东、首句借上平二冬（邻韵）的诗
    # 首句末字"龙"属上平二冬，其余韵脚"风空红"属上平一东
    poem = """
    万里云霄起蛰龙，春回大野遍东风。
    江河解冻鱼争出，草木抽芽鸟破空。
    远岫含青连碧落，繁花照眼映山红。
    一年好景须行乐，莫待霜侵白发翁。
    """
    result = json.loads(check_ge_lv(poem))
    rhyme = result["rhyme"]

    print(f"  押韵一致: {rhyme['same_rhyme_group']}")
    print(f"  韵部: {rhyme['rhyme_groups']}")
    if rhyme.get("borrowed_rhyme"):
        print(f"  首句借韵: {rhyme['borrowed_rhyme']['description']}")

    assert rhyme["same_rhyme_group"], "邻韵应被视为合规"
    assert rhyme.get("borrowed_rhyme"), "应检测到首句借韵"
    print("  PASS: 首句借韵检测正确")


def test_c_variant():
    """C'拗句变形：仄仄平平仄平仄应匹配C'而非C"""
    _parse()

    # 直接测试一行完全匹配 C' 的句子
    line = list("仄仄平平仄平仄")
    result = _match_line(line)
    print(f"  C'匹配结果: {result['best_pattern']} (expected C')")
    print(f"  violations: {result['violations']}")
    assert result["best_pattern"] == "C'", f"应匹配C'，实际: {result['best_pattern']}"
    assert len(result["violations"]) == 0, "C'应有0违规"

    # 测试标准C句（对比）：仄仄平平平仄仄
    line_c = list("仄仄平平平仄仄")
    result_c = _match_line(line_c)
    print(f"  C匹配结果: {result_c['best_pattern']} (expected C)")
    assert result_c["best_pattern"] == "C", f"应匹配C，实际: {result_c['best_pattern']}"

    print("  PASS: C'拗句变形检测正确")


def test_parse_error():
    """格式错误应返回 error"""
    result = json.loads(check_ge_lv("只有一句"))
    assert result.get("error"), "短诗应返回error"
    print("  PASS: 格式错误检测正确")


if __name__ == "__main__":
    print("格律校验引擎测试\n")
    tests = [
        test_clean_poem,
        test_char_info,
        test_match_line,
        test_denggao,
        test_broken_poem,
        test_gu_ping,
        test_borrowed_rhyme,
        test_c_variant,
        test_parse_error,
    ]
    passed = 0
    for t in tests:
        try:
            t()
            passed += 1
        except AssertionError as e:
            print(f"  FAIL: {e}")
        except Exception as e:
            print(f"  ERROR: {type(e).__name__}: {e}")

    print(f"\n{passed}/{len(tests)} 通过")
