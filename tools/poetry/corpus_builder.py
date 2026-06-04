"""将经典诗集导入知识库。

自动处理五种格式：
1. 简单诗：标题 + 多行诗句
2. 极长标题：标题含逗号但末尾无句号
3. 父子题（分块）：父题独占一块，子题各一块
4. 父子题（无子题）：父题+子诗1同块，后续块为无头诗
5. 父子题（内联）：父题→子题→诗句→子题→诗句，全在同一块

核心规律：以 。结尾 = 诗句，不以 。结尾 = 标题。
"""

import os
import re
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tqdm import tqdm
from tools.knowledge_base import KnowledgeBase


_CN_DIGITS = "一二三四五六七八九"


def _ordinal_name(n: int) -> str:
    """整→中文序数词，如 1→'一'、13→'十三'、82→'八十二'"""
    if n < 1:
        return str(n)
    if n <= 9:
        return _CN_DIGITS[n - 1]
    if n <= 19:
        return "十" + (_CN_DIGITS[n - 11] if n > 10 else "")
    if n <= 99:
        tens = n // 10
        ones = n % 10
        return _CN_DIGITS[tens - 1] + "十" + (_CN_DIGITS[ones - 1] if ones > 0 else "")
    # 百位以上
    hundreds = n // 100
    rest = n % 100
    result = _CN_DIGITS[hundreds - 1] + "百"
    if rest == 0:
        return result
    if rest <= 9:
        return result + "零" + _CN_DIGITS[rest - 1]
    return result + _ordinal_name(rest)


_PARENT_PATTERN = re.compile(r"([\d一二三四五六七八九十百千]+)\s*[首咏篇章]")
_CHILD_PATTERN = re.compile(r"^其[一二三四五六七八九十百千]+$")
_CONTENT_END = re.compile(r"[。！？]$")


def _is_preformatted(title: str) -> bool:
    """标题是否已包含'母题 + 其X'格式（示例5：秋兴八首　其一）"""
    return _is_parent_title(title) and bool(re.search(r"其[一二三四五六七八九十百千]+", title))


def _is_content(line: str) -> bool:
    """以 。！？结尾的为诗句内容"""
    return bool(_CONTENT_END.search(line))


def _is_parent_title(title: str) -> bool:
    """标题中包含 XX首/XX咏/XX篇 格式的为父题"""
    return bool(_PARENT_PATTERN.search(title))


def _split_inline_children(lines: list[str], author: str) -> list[dict]:
    """拆分内联子题块（Pattern 5：父题 + 多个子题 + 各自诗句）"""
    parent = lines[0]
    poems = []
    current_title = None
    current_lines = []

    for line in lines[1:]:
        if _is_content(line):
            current_lines.append(line.rstrip("。！？"))
        else:
            if current_title is not None and current_lines:
                poems.append({
                    "title": f"{parent} {current_title}",
                    "author": author,
                    "lines": list(current_lines),
                })
            current_title = line
            current_lines = []

    if current_title is not None and current_lines:
        poems.append({
            "title": f"{parent} {current_title}",
            "author": author,
            "lines": list(current_lines),
        })

    return poems


def _merge_orphan_parents(poems: list[dict]) -> list[dict]:
    """合并无法拆分的父题（示例4：无空行无子题，所有内容在同一块）。

    如果某父题只产生了'X 其一'而没有后续的'其二'等兄弟，
    说明是无法拆分的连续内容，回退为直接用父题作标题。
    """
    result = []
    i = 0
    while i < len(poems):
        poem = poems[i]
        title = poem["title"]
        # 检测 "父题 其一" 格式
        m = re.match(r"^(.+)\s+其一$", title)
        if not m:
            result.append(poem)
            i += 1
            continue

        base = m.group(1)
        # 向后查找是否有兄弟（同 base 的 其二/其三...）
        has_sibling = False
        for j in range(i + 1, len(poems)):
            nt = poems[j]["title"]
            if nt.startswith(base) and re.search(r"其[二三四五六七八九十百千]", nt):
                has_sibling = True
                break
            if not nt.startswith(base):
                break

        if has_sibling:
            result.append(poem)
        else:
            # 孤儿：合并回父题标题
            result.append({**poem, "title": base})
        i += 1

    return result


def parse_poetry_file(filepath: str) -> list[dict]:
    """解析诗集 markdown 文件。

    Returns:
        [{"title": "登高", "author": "杜甫", "lines": ["...", ...]}, ...]
    """
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    basename = os.path.basename(filepath)
    author = os.path.splitext(basename)[0]

    blocks = re.split(r"\n\n+", content.strip())
    poems = []
    parent_title = None
    parent_index = 0

    for block in blocks:
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if not lines:
            continue

        title_lines = [l for l in lines if not _is_content(l)]
        content_lines = [l.rstrip("。！？") for l in lines if _is_content(l)]

        # --- 情况 A：无标题、仅有诗句 → 继承父题（Pattern 4） ---
        if not title_lines and content_lines:
            if parent_title:
                parent_index += 1
                poems.append({
                    "title": f"{parent_title} 其{_ordinal_name(parent_index)}",
                    "author": author,
                    "lines": list(content_lines),
                })
            continue

        # --- 情况 B：仅有标题、无诗句 → 潜在父题（Pattern 3） ---
        if title_lines and not content_lines:
            title = title_lines[0]
            if _is_parent_title(title):
                parent_title = title
                parent_index = 0
                # 父题本身也入库（即使没有诗句），便于搜索时定位组诗
                poems.append({
                    "title": title,
                    "author": author,
                    "lines": [],
                })
            continue

        # --- 情况 C：有标题也有诗句 ---
        # 多标题 → Pattern 5（内联子题）
        if len(title_lines) > 1:
            parent_title = None  # 内联子题自包含，不需要跨块继承
            poems.extend(_split_inline_children(lines, author))
            continue

        title = title_lines[0]

        # 预格式化（示例5：秋兴八首　其一）→ 已是完整标题
        # 但仍需提取父题，因为后续块可能出现裸"其二"（如黄庭坚 弈棋二首呈任公渐）
        if _is_preformatted(title):
            base = re.sub(r"[\s　]*其[一二三四五六七八九十百千]+.*$", "", title)
            parent_title = base if base != title else None
            parent_index = 0
            poems.append({
                "title": title,
                "author": author,
                "lines": list(content_lines),
            })
            continue

        # 父题 + 诗句 → Pattern 4 的第一首
        if _is_parent_title(title) and content_lines:
            parent_title = title
            parent_index = 1
            poems.append({
                "title": f"{title} 其一",
                "author": author,
                "lines": list(content_lines),
            })
            continue

        # 子题 "其X" → Pattern 3 的后续
        if _CHILD_PATTERN.match(title):
            if not parent_title:
                # 兜底：父题未被识别（如"寄清新二禅师颂"不含计数词），
                # 用上一首诗标题（去掉已有的 其X 后缀）作父题
                if poems:
                    prev_base = re.sub(
                        r"[\s　]*其[一二三四五六七八九十百千]+.*$", "",
                        poems[-1]["title"],
                    )
                    if prev_base:
                        parent_title = prev_base
                        parent_index = 0
            if parent_title:
                parent_index += 1
                poems.append({
                    "title": f"{parent_title} {title}",
                    "author": author,
                    "lines": list(content_lines),
                })
                continue
            # parent_title 仍为空 → 退化为普通诗

        # 普通独立诗
        parent_title = None
        parent_index = 0
        poems.append({
            "title": title,
            "author": author,
            "lines": list(content_lines),
        })

    return _merge_orphan_parents(poems)


def build_corpus_kb(poetry_files: list[str], kb: KnowledgeBase = None, clear_old: bool = True):
    """将诗集导入知识库。每句诗为一个独立 chunk，按句号/感叹号/问号分句。"""
    if kb is None:
        kb = KnowledgeBase()

    poetry_sources = [
        f"poetry_corpus:{os.path.splitext(os.path.basename(f))[0]}"
        for f in poetry_files
    ]

    if clear_old:
        try:
            for src in poetry_sources:
                kb.collection.delete(where={"source": src})
            print(f"已清除旧的诗句数据（{len(poetry_sources)} 位诗人）")
        except Exception as e:
            print(f"清除旧数据时出错（首次导入可忽略）: {e}")

    total_poems = 0
    total_lines = 0

    for filepath in tqdm(poetry_files, desc="诗集文件", unit="file"):
        poems = parse_poetry_file(filepath)
        author = poems[0]["author"] if poems else os.path.splitext(os.path.basename(filepath))[0]

        for poem in tqdm(poems, desc=f"  {author}", unit="首", leave=True):
            if not poem["lines"]:
                continue

            # 每句作为一个独立段落，\n\n 分隔后在 add_document 中各成一个 chunk
            content = "\n\n".join(poem["lines"])
            kb.add_document(
                title=f"{poem['title']}（{poem['author']}）",
                content=content,
                source=f"poetry_corpus:{poem['author']}",
            )
            total_poems += 1
            total_lines += len(poem["lines"])

    print(f"\n总计导入 {total_poems} 首诗、{total_lines} 句到知识库")
    return kb


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(script_dir, "data")
    corpus_files = sorted(
        os.path.join(data_dir, f)
        for f in os.listdir(data_dir)
        if f.endswith(".md")
    )
    if not corpus_files:
        print(f"未找到 .md 诗集文件，请检查 {data_dir} 目录。")
    else:
        print(f"发现 {len(corpus_files)} 个诗集文件")
        build_corpus_kb(corpus_files)
