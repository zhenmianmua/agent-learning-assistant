"""平水韵 loader 测试"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from tools.poetry.rhyme.loader import (
    _parse, _char_map, _category_map,
    check_tone, get_category, get_chars_by_category,
    list_all_categories, lookup_rhyme,
)


def test_parse():
    """验证解析结果的数据量"""
    _parse()
    assert 105 <= len(_category_map) <= 108, f"韵部数应在106左右，实际: {len(_category_map)}"
    assert len(_char_map) > 4000, f"字符映射数应>4000，实际: {len(_char_map)}"
    print(f"  PASS: {len(_category_map)} 个韵部, {len(_char_map)} 个字符映射")


def test_check_tone():
    assert check_tone("东") == "平"
    assert check_tone("风") == "平"
    assert check_tone("送") == "仄"
    assert check_tone("月") == "仄"
    assert check_tone("屋") == "仄"
    assert check_tone("江") == "平"
    assert check_tone("董") == "仄"
    assert check_tone("㑳") == "未知"
    print("  PASS: 平仄判断正确")


def test_get_category():
    assert "上平一东" in get_category("东")
    assert "上平三江" in get_category("江")
    assert "入声六月" in get_category("月")
    assert "上平十一真" in get_category("春")
    assert get_category("㑳") == "未知"
    print("  PASS: 韵部归类正确")


def test_get_chars_by_category():
    # 精确匹配
    result = get_chars_by_category("上平三江")
    assert "共15字" in result
    assert "江" in result and "窗" in result and "双" in result

    # 模糊匹配
    result = get_chars_by_category("三江")
    assert "上平三江" in result

    # 不存在的韵部
    result = get_chars_by_category("不存在")
    assert "未找到" in result
    print("  PASS: 韵部字表查询正确")


def test_lookup_rhyme_single_char():
    """单字查询：返回平仄+韵部"""
    # 普通平声字
    result = lookup_rhyme("春")
    assert "平声" in result
    assert "上平十一真" in result

    # 仄声字
    result = lookup_rhyme("雪")
    assert "仄声" in result
    assert "入声九屑" in result

    # 字名冲突：江既是字又在韵部名"三江"中，应优先当字查
    result = lookup_rhyme("江")
    assert "平声" in result
    assert "上平三江" in result
    assert "共" not in result  # 不应该是韵部列表

    # 不在字谱中
    result = lookup_rhyme("㑳")
    assert "不在" in result
    print("  PASS: 单字查询正确（含字名冲突场景）")


def test_lookup_rhyme_category():
    """韵部查询：返回字表"""
    # 精确韵部名
    result = lookup_rhyme("上平一东")
    assert "共73字" in result
    assert "东" in result and "风" in result

    # 模糊韵部名
    result = lookup_rhyme("一东")
    assert "上平一东" in result

    # 非单字也非韵部
    result = lookup_rhyme("山水")
    assert "无法识别" in result
    print("  PASS: 韵部查询正确")


def test_lookup_rhyme_multi_tone():
    """多音字：一字归属多个韵部"""
    # 检查是否有已知多音字
    _parse()
    multi = [ch for ch, entries in _char_map.items() if len(entries) > 1]
    if multi:
        result = lookup_rhyme(multi[0])
        assert "---" in result or "\n" in result
        print(f"  PASS: 多音字查询正确（共{len(multi)}个多音字，测试'{multi[0]}'）")
    else:
        print("  SKIP: 无多音字可测试")


def test_list_all_categories():
    result = list_all_categories()
    assert "上平" in result
    assert "下平" in result
    assert "上声" in result
    assert "去声" in result
    assert "入声" in result
    assert "上平一东" in result
    print("  PASS: 韵部列表正确")


def test_lookup_rhyme_all():
    result = lookup_rhyme("all")
    assert "上平一东" in result
    result = lookup_rhyme("全部")
    assert "上平一东" in result
    print("  PASS: all/全部 查询正确")


if __name__ == "__main__":
    print("平水韵 loader 测试\n")
    tests = [
        test_parse,
        test_check_tone,
        test_get_category,
        test_get_chars_by_category,
        test_lookup_rhyme_single_char,
        test_lookup_rhyme_category,
        test_lookup_rhyme_multi_tone,
        test_list_all_categories,
        test_lookup_rhyme_all,
    ]
    passed = 0
    for t in tests:
        try:
            t()
            passed += 1
        except AssertionError as e:
            print(f"  FAIL: {e}")
        except Exception as e:
            print(f"  ERROR: {e}")

    print(f"\n{passed}/{len(tests)} 通过")
