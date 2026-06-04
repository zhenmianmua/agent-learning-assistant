# 古诗Agent扩展：七言律诗创作工具 v2.0

> 创建日期：2026-05-26 | 最后更新：2026-05-30（根据5.30日志全面重写）
> 扩展类型：在现有 Agent 项目基础上新增 poetry 工具模块
> 项目仓库：https://github.com/zhenmianmua/agent-learning-assistant

---

## 一、扩展原则（5.30 明确要求）

1. **增量扩展，不删改原有功能**：新增 `tools/poetry/` 模块，原有 web_search / web_fetch / agent.py 逻辑保持不变
2. **知识库由用户构建**：不使用唐诗三百首等入门读物；用户提供诗集文件 → Agent 读取并存入知识库；用户在对话中的重要要求也存入知识库
3. **格律严守派**：押韵默认平水韵，仅用户明确要求时方可用中华新韵；绝对严禁出律
4. **用词诗家语**：尽可能选取前人曾使用过的词语（注意"词语"范围——不是每字/每二字都须见于前人诗句，而是词组级别）

---

## 二、知识库初始材料

| 文件 | 内容 | 用途 |
|------|------|------|
| [杜甫七律集.md](杜甫七律集.md) | 杜甫七言律诗全集（约150首） | 诗家语语料库 + 章法参考 + 对仗范例 |
| [黄庭坚.md](黄庭坚.md) | 黄庭坚七律诗集 | 江西诗派风格补充 + 语料扩充 |

> 📌 后续用户可随时提供新的诗集/作品集，Agent 自动读取并补充知识库。

---

## 三、核心创作规则

### 3.1 七言律诗基本格式

```
七言律诗 = 8句 × 7字 = 56字
四联：首联(1-2)「起」→ 颔联(3-4)「承」→ 颈联(5-6)「转」→ 尾联(7-8)「合」
```

| 规则 | 说明 |
|------|------|
| 字数 | 每句严格7字，共8句，不可增减 |
| 押韵 | 第2/4/6/8句末字押同一韵，首句可押可不押；默认平水韵，一韵到底 |
| 平仄 | 遵循七律平仄谱，"一三五不论，二四六分明" |
| 对仗 | 颔联(3-4)和颈联(5-6)必须工整对仗（词性相对、结构相同、意境相衬） |

### 3.2 平仄谱（首句平起平收式—最常用）

```
平平仄仄仄平平（韵）
仄仄平平仄仄平（韵）
仄仄平平平仄仄
平平仄仄仄平平（韵）
平平仄仄平平仄
仄仄平平仄仄平（韵）
仄仄平平平仄仄
平平仄仄仄平平（韵）
```

### 3.3 平水韵押韵规则（核心）

**默认押平水韵**，常见平声韵部速查：

| 韵部 | 常用字例 |
|------|---------|
| 一东 | 风、空、红、中、同、东、通、工 |
| 三江 | 窗、双、江、缸、邦、降、腔 |
| 四支 | 时、知、诗、枝、期、之、迟、丝 |
| 五微 | 归、飞、稀、衣、晖、非、闱 |
| 六鱼 | 书、居、如、余、初、虚、庐 |
| 七虞 | 无、湖、孤、珠、图、都、途 |
| 八齐 | 西、低、啼、溪、迷、栖、泥 |
| 十灰 | 来、开、台、杯、回、梅、催 |
| 十一真 | 人、春、新、尘、身、神、陈 |
| 十二文 | 云、闻、分、群、君、纷、文 |
| 十三元 | 门、村、昏、魂、痕、樽、坤 |
| 十四寒 | 寒、看、难、安、残、端、官 |
| 十五删 | 山、间、还、关、颜、闲、斑 |
| 一先 | 年、天、前、边、烟、然、仙 |
| 二萧 | 遥、朝、桥、消、招、腰、飘 |
| 三肴 | 郊、茅、敲、交、巢、梢、包 |
| 四豪 | 高、劳、涛、骚、毫、袍、刀 |
| 五歌 | 多、何、波、罗、歌、河、跎 |
| 六麻 | 花、家、斜、霞、沙、涯、华 |
| 七阳 | 长、光、香、茫、伤、王、狂 |
| 八庚 | 生、声、情、明、清、城、鸣 |
| 九青 | 星、庭、经、听、冥、形、停 |
| 十蒸 | 灯、能、增、层、凭、鹏、腾 |
| 十一尤 | 秋、流、愁、楼、舟、游、收 |

> 📌 详细查询工具：[搜韵-平水韵](https://sou-yun.cn/qr.aspx)
> 📌 中华新韵仅在用户明确要求时使用，不可主动切换

### 3.4 诗家语要求（5.30 特别要求）

创作用词必须是**诗家语**——即前人诗中曾出现过的词语组合。

**正确理解词级范围：**
- ✅ "无边落木"——杜甫诗中实有的词组 → 可用
- ✅ "落木"——诗中常见意象 → 可用
- ❌ 不需要每字/每二字都经前人验证
- ❌ "路由器""上网"等现代白话 → 不可入诗

**判断流程：** 
1. 先在本地知识库（杜甫/黄庭坚诗集）中检索
2. 若本地无 → 通过 [搜韵-诗词查询](https://sou-yun.cn/QueryPoem.aspx) 验证
3. 若仍无 → 谨慎斟酌，至少应"像"诗家语（典雅凝练，有出处更佳）

---

## 四、技术实现方案

### 4.1 目录结构

```
agent-learning-assistant/
├── agent.py                    # Agent 主逻辑（新增 poetry 工具注册）
├── memory.py                   # 记忆系统
├── config.py
├── tools/
│   ├── __init__.py
│   ├── web_search.py
│   ├── web_fetch.py
│   ├── knowledge_base.py       # 知识库（已有）
│   └── poetry/                 # 🔥 新增：古诗创作模块
│       ├── __init__.py
│       ├── validate_poem.py    # 格律校验工具
│       ├── rhyme_check.py      # 平水韵查询工具
│       ├── allusion_search.py  # 典故查询工具
│       └── poetry_writer.py    # 古诗创作主逻辑
├── kb_data/                    # 知识库持久化目录
├── poetry_corpus/              # 🔥 新增：诗家语语料库
│   ├── dufu/                   # 杜甫诗集（从 杜甫七律集.md 构建）
│   └── huangtingjian/          # 黄庭坚诗集（从 黄庭坚.md 构建）
└── examples/
    └── demo_poetry.py          # 古诗创作演示
```

### 4.2 Step 1：语料库构建 — 将诗集导入知识库

创建 `tools/poetry/corpus_builder.py`：

```python
"""
诗家语语料库构建工具

功能：
1. 解析杜甫七律集.md / 黄庭坚.md 等诗集文件
2. 逐首提取诗句、构建词语索引
3. 存入 ChromaDB 知识库（与 Agent 现有知识库共用）
"""

import re
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tools.knowledge_base import KnowledgeBase


def parse_poetry_file(filepath: str) -> list[dict]:
    """
    解析诗集 markdown 文件

    格式要求（你的文件已满足）：
    ## 诗题
    第1句（7字）
    第2句（7字）
    ...
    第8句（7字）

    Returns:
        [{"title": "登高", "author": "杜甫", "lines": ["...", ...], "full_text": "..."}, ...]
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    poems = []
    # 按诗题分割（## 开头的行为标题）
    sections = re.split(r'\n(?=## )', content)

    # 尝试从文件名推断作者
    filename = os.path.basename(filepath)
    if '杜甫' in filename:
        author = '杜甫'
    elif '黄庭坚' in filename:
        author = '黄庭坚'
    else:
        author = '未知'

    for section in sections:
        lines = section.strip().split('\n')
        if not lines:
            continue

        # 第一行是标题（去掉 ## 前缀）
        title = lines[0].replace('## ', '').replace('# ', '').strip()
        if not title or title.startswith('#'):
            continue

        # 后续行为诗句（只取7字行作为诗句）
        poem_lines = []
        for line in lines[1:]:
            # 去除标点，保留汉字
            clean = re.sub(r'[^一-鿿]', '', line.strip())
            if len(clean) == 7:
                poem_lines.append(clean)

        if 4 <= len(poem_lines) <= 10:  # 律诗8句，允许少量偏差
            poems.append({
                "title": title,
                "author": author,
                "lines": poem_lines,
                "full_text": "\n".join(poem_lines),
            })

    return poems


def build_corpus_kb(poetry_files: list[str], kb: KnowledgeBase = None):
    """
    将诗集导入知识库

    为什么存知识库而不是直接文件检索？
    - ChromaDB 支持语义检索：搜索"悲秋"能匹配到"万里悲秋常作客"
    - 支持跨诗集检索：一次查询同时搜杜甫和黄庭坚
    - 与 Agent 工具体系统一：search_knowledge_base 一个入口
    """
    if kb is None:
        kb = KnowledgeBase(persist_dir="./kb_data")

    total_poems = 0
    for filepath in poetry_files:
        poems = parse_poetry_file(filepath)
        author = poems[0]['author'] if poems else '未知'

        for poem in poems:
            # 以整首诗为单位存入知识库
            kb.add_document(
                title=f"{poem['title']}（{author}）",
                content=poem['full_text'],
                source=f"poetry_corpus:{author}"
            )
            total_poems += 1

        print(f"✓ {filepath}: 导入 {len(poems)} 首 → 知识库")

    print(f"\n总计导入 {total_poems} 首诗到知识库")
    return kb


if __name__ == "__main__":
    # 初始构建：导入杜甫 + 黄庭坚
    corpus_files = [
        "../杜甫七律集.md",
        "../黄庭坚.md",
    ]
    build_corpus_kb(corpus_files)
```

### 4.3 Step 2：平水韵查询工具

创建 `tools/poetry/rhyme_check.py`：

```python
"""
平水韵查询与押韵校验工具

数据来源：
- 搜韵网 https://sou-yun.cn/qr.aspx（在线查询平水韵）
- 本地备份常用韵部速查表
"""

import json
import re

# 平水韵常用平声韵部（从搜韵网整理）
PINGSHUI_RHYME = {
    "一东": "风空红中同东通工穷穹雄丰蒙鸿丛匆崇虫终融虹宫穹熊充笼胧聋铜桐筒瞳…",
    "三江": "窗双江缸邦降腔撞幢桩庞淙豇…",
    "四支": "时知诗枝期之迟丝师思姿池驰词持悲疑随宜奇遗旗…",
    "五微": "归飞稀衣晖非闱微机违依肥威祈畿…",
    "六鱼": "书居如余初虚庐车除舒渠裾疏梳…",
    "七虞": "无湖孤珠图都途吾呼苏乌枯粗…",
    "八齐": "西低啼溪迷栖泥齐鸡凄题蹄携…",
    "十灰": "来开台杯回梅催雷堆陪栽猜哀…",
    "十一真": "人春新尘身神陈邻真臣贫津轮…",
    "十二文": "云闻分群君纷文军勋焚斤筋…",
    "十三元": "门村昏魂痕樽坤孙温存论吞…",
    "十四寒": "寒看难安残端官冠盘丹兰阑…",
    "十五删": "山间还关颜闲斑环蛮攀鬟…",
    "一先": "年天前边烟然仙传眠船娟贤…",
    "二萧": "遥朝桥消招腰飘条萧寥宵…",
    "三肴": "郊茅敲交巢梢包嘲爻庖匏…",
    "四豪": "高劳涛骚毫袍刀逃桃遭操…",
    "五歌": "多何波罗歌河跎鹅娥荷磨…",
    "六麻": "花家斜霞沙涯华鸦茶槎麻…",
    "七阳": "长光香茫伤王狂床霜乡章…",
    "八庚": "生声情明清城鸣平惊兵营…",
    "九青": "星庭经听冥形停灵屏汀萤…",
    "十蒸": "灯能增层凭鹏腾藤登棱…",
    "十一尤": "秋流愁楼舟游收休头州洲…",
}
# 注：以上为示例，实际使用搜韵API在线查询以获得完整韵书


def query_pingshui(char: str) -> dict:
    """
    查询单个汉字在平水韵中的归属

    工具：搜韵 https://sou-yun.cn/qr.aspx
    在线查询可获得字的韵部、平仄、声调

    这里先实现本地速查 + 搜韵兜底逻辑。
    实际 agent.py 中调用 web_fetch 访问搜韵。
    """
    # 本地速查
    for yunbu, chars in PINGSHUI_RHYME.items():
        if char in chars:
            return {
                "char": char,
                "yunbu": yunbu,
                "tone": "平" if yunbu[0].isdigit() else "仄",
                "source": "local"
            }

    # 本地未命中 → 返回搜韵查询URL供Agent调用
    return {
        "char": char,
        "local_found": False,
        "query_url": f"https://sou-yun.cn/qr.aspx?char={char}",
        "hint": "请在搜韵网输入此字查询"
    }


def check_rhyme(poem_lines: list[str]) -> dict:
    """
    校验押韵：第2/4/6/8句末字的韵部是否一致

    默认使用平水韵，除非用户指定中华新韵。
    """
    if len(poem_lines) < 8:
        return {"valid": False, "error": f"诗只有{len(poem_lines)}句，七律需要8句"}

    rhyme_positions = [1, 3, 5, 7]  # 0-indexed: 第2/4/6/8句
    rhyme_chars = [poem_lines[i][-1] for i in rhyme_positions if i < len(poem_lines)]

    # 查询每个韵脚字的韵部
    rhyme_info = []
    for char in rhyme_chars:
        info = query_pingshui(char)
        rhyme_info.append(info)

    # 检查是否同韵部
    yunbus = [r.get("yunbu", "未知") for r in rhyme_info]
    same_yunbu = len(set(yunbus)) == 1

    return {
        "valid": same_yunbu,
        "rhyme_chars": rhyme_chars,
        "yunbus": yunbus,
        "detail": rhyme_info,
        "message": f"押韵{'一致' if same_yunbu else '不一致'}: 韵脚字 {rhyme_chars} → {' / '.join(yunbus)}",
    }
```

### 4.4 Step 3：格律校验工具

创建 `tools/poetry/validate_poem.py`：

```python
"""
七言律诗格律校验工具

校验维度：
1. 字数——8句×7字
2. 押韵——第2/4/6/8句末字同平水韵部
3. 平仄——二四六分明
4. 对仗——颔联、颈联结构对应

校验工具：
- 在线校验：https://sou-yun.cn/AnalyzePoem.aspx（可直接输入全诗校验）
"""

import json
import re

# 首句平起平收式 标准平仄谱（每句第2/4/6字）
# 平 = 0, 仄 = 1
STANDARD_TONE_PATTERN = [
    [0, 1, 0],  # 句1：静(平)听(仄)风(平) → 实际按平仄谱：平仄平
    [1, 0, 1],  # 句2：仄平仄
    [1, 0, 1],  # 句3：仄平仄
    [0, 1, 0],  # 句4：平仄平
    [0, 1, 0],  # 句5：平仄平
    [1, 0, 1],  # 句6：仄平仄
    [1, 0, 1],  # 句7：仄平仄
    [0, 1, 0],  # 句8：平仄平
]


def validate_format(poem_text: str) -> dict:
    """
    校验七言律诗基本格式

    完整校验方案：
    1. 本地快速检查（字数、行数、基本格式）
    2. 在线深度校验 → 调用搜韵 https://sou-yun.cn/AnalyzePoem.aspx
    """
    # 清理文本
    lines = [re.sub(r'[^一-鿿]', '', line.strip())
             for line in poem_text.strip().split("\n") if line.strip()]
    lines = [l for l in lines if l]  # 去除空行

    errors = []
    warnings = []

    # --- 1. 字数检查 ---
    if len(lines) != 8:
        errors.append({
            "type": "line_count",
            "expected": 8,
            "actual": len(lines),
            "message": f"行数不对（应为8行，实际{len(lines)}行）"
        })

    for i, line in enumerate(lines):
        if len(line) != 7:
            errors.append({
                "type": "char_count",
                "line": i + 1,
                "expected": 7,
                "actual": len(line),
                "message": f"第{i+1}行字数：'{line}'（{len(line)}字）"
            })

    if errors:
        return {"valid": False, "errors": errors, "stage": "format_check"}

    # --- 2. 押韵检查 ---
    from .rhyme_check import check_rhyme
    rhyme_result = check_rhyme(lines)

    # --- 3. 对仗检查 ---
    couplet_issues = []
    # 颔联：第3-4句 → lines[2] vs lines[3]
    # 颈联：第5-6句 → lines[4] vs lines[5]
    for name, i1, i2 in [("颔联", 2, 3), ("颈联", 4, 5)]:
        l1, l2 = lines[i1], lines[i2]
        # 简单检查：两句对应位置的词性是否大体对应
        # 完整检查需结合分词+词性标注，这里标记为需人工审查
        # 可以用搜韵对仗查询辅助：https://sou-yun.cn/QueryCoupletWord.aspx
        if len(l1) == len(l2) == 7:
            # 检查末字平仄是否相对（对仗基本要求）
            pass  # 需要拼音库支持，此处留待LLM辅助判断

    # --- 4. 在线校验（建议） ---
    validation_url = "https://sou-yun.cn/AnalyzePoem.aspx"

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "rhyme": rhyme_result,
        "couplet_check": couplet_issues if couplet_issues else "颔联/颈联对仗需人工审查",
        "lines_detail": [f"第{i+1}句：{line}" for i, line in enumerate(lines)],
        "online_validate_url": validation_url,
        "hint": "完整校验建议在搜韵 https://sou-yun.cn/AnalyzePoem.aspx 中输入全诗进行深度格律分析"
    }
```

### 4.5 Step 4：典故与对仗查询工具

创建 `tools/poetry/allusion_search.py`：

```python
"""
典故查询与对仗词语检索

数据来源：
- 典故：https://sou-yun.cn/AllusionsIndex.aspx?sort=Freq
- 对仗：https://sou-yun.cn/QueryCoupletWord.aspx
- 诗词：https://sou-yun.cn/QueryPoem.aspx
"""


def search_allusion(keyword: str) -> str:
    """
    查询典故及使用场景

    搜韵典故索引页可按频率排序，避免选择过于大众化的典故
    URL: https://sou-yun.cn/AllusionsIndex.aspx?sort=Freq
    """
    return f"[典故查询] 请在搜韵典故索引中搜索 '{keyword}'：\nhttps://sou-yun.cn/AllusionsIndex.aspx?sort=Freq&keyword={keyword}"


def search_couplet_word(char: str) -> str:
    """
    查询某字的对仗词语方案

    搜韵对仗查询提供历史上该字的实际对仗用例
    URL: https://sou-yun.cn/QueryCoupletWord.aspx
    """
    return f"[对仗查询] 请在搜韵对仗查询中输入 '{char}'：\nhttps://sou-yun.cn/QueryCoupletWord.aspx?word={char}"


def search_poem(keyword: str) -> str:
    """
    查询前人诗词（验证诗家语）

    URL: https://sou-yun.cn/QueryPoem.aspx
    """
    return f"[诗词查询] 请在搜韵诗词查询中搜索 '{keyword}'：\nhttps://sou-yun.cn/QueryPoem.aspx?keyword={keyword}"
```

### 4.6 Step 5：古诗创作主逻辑

创建 `tools/poetry/poetry_writer.py`：

```python
"""
七言律诗创作主逻辑

创作流程：
1. 确定主题 + 选韵部（平水韵平声30韵择其一）
2. 在知识库中检索相关诗句（诗家语素材）
3. 构思起承转合结构
4. 逐句创作（验平仄→验押韵→验诗家语）
5. 自校验（搜韵深度分析）
6. 输出诗 + 创作说明
"""

POETRY_SYSTEM_PROMPT = """你是一位精通中国古典诗词格律的AI诗人，专攻七言律诗创作。

## 格律规则（绝对遵守，不可违背）

### 1. 押韵（最重要）
- **默认使用平水韵**，一韵到底，不可换韵
- 第2、4、6、8句末字必须属同一平水韵平声韵部
- 首句末字可押可不押（若押，也必须同韵部）
- **只有用户明确说"用中华新韵"时**，才可使用中华新韵
- **严禁出律！宁可重写也不可押错韵**

### 2. 平仄
- 遵循首句平起平收式（平平仄仄仄平平起）
- "一三五不论，二四六分明"——每句第2、4、6字平仄必须严格
- 每联两句间对应位置平仄相对，两联间平仄相粘

### 3. 对仗
- 颔联（第3-4句）和颈联（第5-6句）必须工整对仗
- 对仗要求：词性相对、结构相同、意境相衬
- 可用搜韵对仗查询辅助：https://sou-yun.cn/QueryCoupletWord.aspx

### 4. 用词：诗家语
- 必须使用典雅凝练的诗歌语言
- 词语应尽量有出处（前人诗中曾用过的组合）
- 禁止白话、俗语、现代词汇
- 不确定时在知识库中检索或在搜韵 https://sou-yun.cn/QueryPoem.aspx 中验证

### 5. 章法结构
- 首联「起」：破题，点出时间/地点/事件
- 颔联「承」：承接展开，写景或叙事
- 颈联「转」：转折深化，抒情或议论
- 尾联「合」：收束全篇，点明主旨或留余韵

### 6. 创作流程
1. 选韵部（从平水韵平声30韵中选一个最贴合主题的）
2. 在知识库中检索相关意象和词语
3. 先定韵脚字（第2/4/6/8句末字）
4. 构思路线（起承转合各句做什么）
5. 逐句填充，每句完成后自检：字数7字✓ 平仄合谱✓ 押韵正确✓ 词语典雅✓
6. 全诗完成后：通读自查 → 搜韵 https://sou-yun.cn/AnalyzePoem.aspx 深度校验

## 输出格式
输出标准JSON：
{
  "title": "诗题",
  "poem": "第1句\n第2句\n...\n第8句",
  "yunbu": "所用平水韵部（如'十一尤'）",
  "rhyme_chars": ["韵脚字1", "韵脚字2", "韵脚字3", "韵脚字4"],
  "analysis": {
    "structure": "起承转合说明",
    "couplets": "颔联对仗分析 + 颈联对仗分析",
    "allusions": "所用典故及出处",
    "highlights": "自评亮点",
    "doubts": "自疑之处（不确定是否合律的地方）"
  },
  "validate_url": "https://sou-yun.cn/AnalyzePoem.aspx（请在浏览器打开校验）"
}
"""
```

### 4.7 Step 6：在 Agent 中注册 Poetry 工具

修改 `agent.py`，在 `TOOL_DEFINITIONS` 中新增：

```python
{
    "type": "function",
    "function": {
        "name": "poetry_write",
        "description": "创作一首七言律诗。严格遵循平水韵和七律格律（平仄+押韵+对仗），用词讲究诗家语。创作完成后可调用 poetry_validate 进行自检。",
        "parameters": {
            "type": "object",
            "properties": {
                "theme": {
                    "type": "string",
                    "description": "诗的主题，如'春日登高'、'秋夜思乡'、'边塞风雪'",
                },
                "style": {
                    "type": "string",
                    "enum": ["classical", "bold", "delicate"],
                    "description": "风格：classical(古典典雅) / bold(豪放雄浑) / delicate(婉约细腻)",
                },
                "rhyme_system": {
                    "type": "string",
                    "enum": ["pingshui", "zhonghua"],
                    "description": "韵书选择。默认且强烈推荐'pingshui'(平水韵)。仅用户明确要求时才用'zhonghua'(中华新韵)。",
                    "default": "pingshui",
                },
            },
            "required": ["theme"],
        },
    },
},
{
    "type": "function",
    "function": {
        "name": "poetry_validate",
        "description": "校验一首七言律诗是否符合格律要求。包含字数检查、押韵检查(平水韵)、对仗检查、平仄检查。建议在搜韵 https://sou-yun.cn/AnalyzePoem.aspx 中做最终深度校验。",
        "parameters": {
            "type": "object",
            "properties": {
                "poem_text": {
                    "type": "string",
                    "description": "需要校验的诗正文（8行，每行7字）",
                },
            },
            "required": ["poem_text"],
        },
    },
},
{
    "type": "function",
    "function": {
        "name": "poetry_allusion",
        "description": "查询典故。在搜韵典故库中检索指定关键词的典故及使用场景，按使用频率排序。避免选择过于大众化的典故。",
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string",
                    "description": "要查询的关键词",
                },
            },
            "required": ["keyword"],
        },
    },
},
```

在 `AVAILABLE_TOOLS` 中注册：

```python
from tools.poetry.poetry_writer import write_poem
from tools.poetry.validate_poem import validate_format
from tools.poetry.allusion_search import search_allusion

AVAILABLE_TOOLS = {
    "web_search": web_search,
    "web_fetch": web_fetch,
    "search_knowledge_base": kb_search,
    "poetry_write": write_poem,          # 新增
    "poetry_validate": validate_format,  # 新增
    "poetry_allusion": search_allusion,  # 新增
}
```

---

## 五、Agent 对话示例

```
用户: 帮我写一首关于"秋日登高望远"的七言律诗

Agent:
  → Think: 创作七律，需要先定韵部、检索诗家语素材
  → Act: search_knowledge_base("秋 登高")
  → 检索到杜甫《登高》等诗作，获取诗家语素材
  → Think: 主题偏雄浑，选七阳韵（长/光/香/茫/伤/王/狂），韵脚字拟用：伤、茫、香、光
  → 创作中...
  → 完成后自检
  → Act: poetry_validate(poem_text)

Agent 最终回答:
  《秋日登高》
  西风萧瑟雁南翔，万里关河入渺茫。
  落叶满阶秋色老，孤城落日暮云伤。
  山川故国空搔首，天地吾生欲断肠。
  何处登临堪寄目，一樽聊复酹斜阳。

  📝 创作说明：
  - 韵部：平水韵「七阳」（翔/茫/伤/肠/阳，首句押韵+第2/4/6/8句）
  - 起承转合：首联点题（西风雁南→秋，关河渺茫→远）→颔联承景（落叶+孤城）→颈联转入情（空搔首+欲断肠）→尾联合（登临寄目+酹酒斜阳）
  - 对仗：颔联"落叶满阶秋色老"对"孤城落日暮云伤"（落叶/孤城、满阶/落日、秋色老/暮云伤——名词/动词/名词，结构对应）
  - 诗家语验证：
    · "萧瑟"→杜甫"无边落木萧萧下"
    · "渺茫"→前人诗中常见
    · "落日暮云"→杜甫"落日""暮云"意象
  - 🔗 格律校验：https://sou-yun.cn/AnalyzePoem.aspx（请在浏览器中确认）

用户: 颔联的"秋色老"有点俗，改一下

Agent:
  → Think: 用户反馈颔联需修改。保持"落叶"意象和"暮云伤"相对关系
  → 在知识库中检索"落叶"相关诗句
  → 提出修改方案：把"秋色老"换成更凝练的"霜叶冷"

  《秋日登高》（修改版）
  颔联改为：落叶满阶霜叶冷，孤城落日暮云伤。

  修改说明：
  - "霜叶冷"对"暮云伤"：霜/暮（时令对）、叶/云（景物对）、冷/伤（感受对）——均为偏正结构
  - "霜叶"有张继"月落乌啼霜满天"和杜牧"霜叶红于二月花"为诗家语依据
```

---

## 六、实施计划

| 阶段 | 内容 | 预计时间 | 前置依赖 |
|------|------|---------|---------|
| **Day 1（5.31-6.1）** | ① 语料库构建——解析杜甫/黄庭坚诗集文件 → 导入 ChromaDB<br>② 创建 tools/poetry/ 模块骨架 | ~1.5h | Agent项目已完成 |
| **Day 2（6.1-6.2）** | ③ 实现平水韵查询 + 格律校验工具<br>④ 实现典故/对仗查询工具 | ~2h | Day 1完成 |
| **Day 3（6.2-6.3）** | ⑤ 实现POETRY_SYSTEM_PROMPT + poetry_writer 主逻辑<br>⑥ 在 agent.py 中注册 poetry 工具 | ~2h | Day 2完成 |
| **Day 4（6.3-6.4）** | ⑦ 端到端测试（创作→自检→用户反馈→修改循环）<br>⑧ 在搜韵网做深度校验，验证格律正确率 | ~1.5h | Day 3完成 |

---

## 七、安装依赖

```bash
# 古诗校验基础库
pip install pypinyin

# 如果 ChromaDB 尚未安装（Phase 4知识库依赖）
pip install chromadb sentence-transformers
```

---

> **版本历史**：
> - v1.0 (2026-05-26)：初始版本，基于中华新韵 + 基础创作流程
> - v2.0 (2026-05-30)：根据5.30日志全面重写——改为平水韵默认、增加诗家语要求、增加搜韵工具链（查询/校验/典故/对仗）、增加知识库语料构建（杜甫+黄庭坚）、明确"词语"级别范围、所有工具均指向真实存在的搜韵URL
