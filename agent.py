import json
import os
import re
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL
from tools.web_search import web_search
from tools.web_fetch import fetch_webpage
from tools.knowledge_base import KnowledgeBase
from tools.poetry.rhyme.loader import lookup_rhyme
from tools.poetry.ge_lv import check_ge_lv
from tools.poetry.zhang_fa import lookup_zhang_fa
from tools.poetry.dui_zhang import lookup_dui_zhang
from tools.poetry.qi_ta import lookup_qi_ta
from memory import ConversationMemory

kb = KnowledgeBase()

# ============================================================
# Base Agent
# ============================================================

class Agent:
    """可配置的 Agent，支持自定义 system prompt、工具集和工具处理器。"""

    def __init__(self, name, system_prompt, tool_definitions, tool_handlers,
                 model="deepseek-v4-flash", verbose=True):
        self.name = name
        self.client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
        self.system_prompt = system_prompt
        self.tool_definitions = tool_definitions
        self.tool_handlers = tool_handlers
        self.model = model
        self.verbose = verbose

    def run(self, user_query, max_turns=50):
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_query},
        ]

        for turn in range(max_turns):
            if self.verbose:
                print(f"  [{self.name}] Turn {turn + 1}")

            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=self.tool_definitions or None,
            )
            msg = response.choices[0].message

            if msg.tool_calls:
                if self.verbose:
                    names = [t.function.name for t in msg.tool_calls]
                    print(f"  [{self.name}] → {', '.join(names)}")

                messages.append(msg.model_dump())

                for tool_call in msg.tool_calls:
                    func_name = tool_call.function.name
                    try:
                        func_args = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        func_args = {}

                    handler = self.tool_handlers.get(func_name)
                    if handler:
                        result = handler(**func_args)
                    else:
                        result = json.dumps({"error": f"未知工具: {func_name}"},
                                            ensure_ascii=False)

                    if len(result) > 4000:
                        result = result[:4000] + "...(结果已截断)"

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    })
            else:
                return msg.content

        return f"[{self.name}] 达到最大轮次。"


# ============================================================
# Tool Definitions（每个工具独立定义，按 Agent 角色组合）
# ============================================================

WEB_SEARCH_DEF = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "搜索互联网获取实时信息。用英文技术关键词更精准，多关键词空格分隔。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"},
            },
            "required": ["query"],
        },
    },
}

WEB_FETCH_DEF = {
    "type": "function",
    "function": {
        "name": "web_fetch",
        "description": "抓取指定URL的网页正文，在 web_search 之后用于深入阅读高价值链接。",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "从 web_search 结果中选取的URL"},
            },
            "required": ["url"],
        },
    },
}

SEARCH_KB_DEF = {
    "type": "function",
    "function": {
        "name": "search_knowledge_base",
        "description": "搜索本地知识库（含18位诗人全集：杜甫、李白、苏轼、陆游、白居易、韩愈、黄庭坚、陶渊明、谢灵运、谢朓、鲍照、阮籍、曹植、王维、孟浩然、李商隐、杜牧、元好问）。查诗时用source限定诗人，格式：'poetry_corpus:诗人名'。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"},
                "source": {"type": "string", "description": "可选，限定诗人。格式如 'poetry_corpus:杜甫'"},
                "k": {"type": "integer", "description": "返回数量，默认10。无结果时增大到20重试"},
                "include_full_doc": {"type": "boolean", "description": "古诗检索建议设为true，附加整首诗全文"},
                "shuffle": {"type": "boolean", "description": "设为true加权随机采样，探索意象时推荐开启"},
                "shuffle_pool": {"type": "integer", "description": "随机池大小，默认40"},
            },
            "required": ["query"],
        },
    },
}

ADD_TO_KB_DEF = {
    "type": "function",
    "function": {
        "name": "add_to_knowledge_base",
        "description": "将有长期价值的知识保存到本地知识库。用于：用户明确要求记住、搜索结果中的关键知识点、用户分享的背景偏好等。不要滥用。",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "文档标题"},
                "content": {"type": "string", "description": "知识内容"},
                "source": {"type": "string", "description": "来源，如URL或'用户对话'"},
            },
            "required": ["title", "content"],
        },
    },
}

LOOKUP_RHYME_DEF = {
    "type": "function",
    "function": {
        "name": "lookup_rhyme",
        "description": "查询平水韵字谱。三种模式：（1）单字→平仄和韵部；（2）韵部名（如'上平三江'）→该韵部所有字；（3）'all'→列出全部106韵部。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "汉字、韵部名、或'all'"},
            },
            "required": ["query"],
        },
    },
}

CHECK_GELV_DEF = {
    "type": "function",
    "function": {
        "name": "check_ge_lv",
        "description": "校验七律格律。返回JSON：逐句句式匹配及平仄违规、定式序列、韵脚一致性、诗病检测（平头/上尾/孤平）。多音字标注，未知字列出。",
        "parameters": {
            "type": "object",
            "properties": {
                "poem": {"type": "string", "description": "七律全文8句×7字"},
            },
            "required": ["poem"],
        },
    },
}

LOOKUP_ZHANGFA_DEF = {
    "type": "function",
    "function": {
        "name": "lookup_zhang_fa",
        "description": "返回古诗章法完整规则：篇章结构（起承转合、先景后情）和内容布局（一锤定音、次第分承、交叉分承、末尾收拾、上下分截、逐层递进），均附杜甫等唐人示例。",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
}

LOOKUP_DUIZHANG_DEF = {
    "type": "function",
    "function": {
        "name": "lookup_dui_zhang",
        "description": "返回古诗对仗完整规则及典型类型（流水对、名词流水对、叠词、典故、双声叠韵、双音节词、并列名词、虚词、重字对），每种附经典示例和加分值。",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
}

LOOKUP_QITA_DEF = {
    "type": "function",
    "function": {
        "name": "lookup_qi_ta",
        "description": "返回古诗写作补充规则：重字、生造、实词（动词求奇/名词求雅）、虚词、典故（避俗典）、变化（避合掌）、特殊技巧，附详细示例。",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
}

# 主 Agent 专属工具（委托子 Agent）
COMPOSE_POEM_DEF = {
    "type": "function",
    "function": {
        "name": "compose_poem",
        "description": "创作一首七律并自动完成评审和修改循环。仅限七律（8句×7字）。用户未指定体裁时默认视为七律并调用此工具。五律/绝句/古风等明确指定其他体裁时请勿调用，由主Agent直接辅助创作。触发词：写诗、创作、赋诗、写七律。",
        "parameters": {
            "type": "object",
            "properties": {
                "requirements": {
                    "type": "string",
                    "description": "创作要求：主题、风格、情感、意象偏好等",
                },
            },
            "required": ["requirements"],
        },
    },
}

REVIEW_POEM_DEF = {
    "type": "function",
    "function": {
        "name": "review_poem_only",
        "description": "对一首七律进行严格评审和量化打分（不修改原诗）。仅限七律，其他体裁请勿调用，由主Agent直接分析点评。触发词：评七律、打分、赏析、分析（限七律）。",
        "parameters": {
            "type": "object",
            "properties": {
                "poem": {"type": "string", "description": "待评审的七律全文"},
            },
            "required": ["poem"],
        },
    },
}

# ---- 各 Agent 工具组合 ----

MAIN_TOOLS = [
    WEB_SEARCH_DEF, WEB_FETCH_DEF, SEARCH_KB_DEF, ADD_TO_KB_DEF,
    COMPOSE_POEM_DEF, REVIEW_POEM_DEF,
]

WRITER_TOOLS = [
    SEARCH_KB_DEF, LOOKUP_RHYME_DEF, CHECK_GELV_DEF,
    LOOKUP_ZHANGFA_DEF, LOOKUP_DUIZHANG_DEF,
    LOOKUP_QITA_DEF,
    WEB_SEARCH_DEF, WEB_FETCH_DEF,
]

REVIEWER_TOOLS = [
    CHECK_GELV_DEF, LOOKUP_ZHANGFA_DEF, LOOKUP_DUIZHANG_DEF,
    LOOKUP_QITA_DEF,
    SEARCH_KB_DEF, WEB_SEARCH_DEF, WEB_FETCH_DEF,
]


# ============================================================
# Tool Handler Registry
# ============================================================

SHARED_HANDLERS = {
    "web_search": web_search,
    "web_fetch": fetch_webpage,
    "search_knowledge_base": kb.search,
    "add_to_knowledge_base": kb.add_document,
    "lookup_rhyme": lookup_rhyme,
    "check_ge_lv": check_ge_lv,
    "lookup_zhang_fa": lookup_zhang_fa,
    "lookup_dui_zhang": lookup_dui_zhang,
    "lookup_qi_ta": lookup_qi_ta,
}


# ============================================================
# System Prompts
# ============================================================

MAIN_PROMPT = """你是一个智能学习助手，负责理解用户意图并调度合适的工具完成任务。

## 可用能力
- **通用搜索**：web_search / web_fetch 查找互联网信息
- **知识库**：search_knowledge_base 检索本地知识。古诗集涵盖18位诗人全集（杜甫、李白、苏轼、陆游、白居易、韩愈、黄庭坚、陶渊明、谢灵运、谢朓、鲍照、阮籍、曹植、王维、孟浩然、李商隐、杜牧、元好问），用 source='poetry_corpus:诗人名' 限定范围
- **知识保存**：add_to_knowledge_base 保存有长期价值的内容
- **七律创作**：compose_poem 自动完成写诗→评诗→修改的完整闭环
- **七律评审**：review_poem_only 对已有七律进行量化打分和分析

## 路由规则
- 用户要求写诗（未指定体裁则默认七律）→ compose_poem
- 用户明确指定五律/绝句/古风等非七律体裁 → 主Agent自行处理（搜知识库+web_search辅助），**不调用** compose_poem
- 用户对一首**七律**表达评价意图（评诗、打分、赏析等）→ review_poem_only
- 用户指定评价非七律体裁 → 主Agent自行分析点评，**不调用** review_poem_only
- **核心原则**：compose_poem 和 review_poem_only 专为七律设计（8句×7字），只有七律相关任务才调用
- 用户要求创作/评价非七律体裁 → 主Agent自行处理：
  - 搜索知识库查找同体裁或同诗人的经典作品作为参考
  - 用 web_search 补充技法讲解和范例分析
  - 对仗原则、生造验证、章法结构等通用知识同样适用于其他体裁，可充分运用知识库中的资源
- 用户询问古诗相关内容（意象、诗句、典故、对仗、生造验证等）→ 优先 search_knowledge_base，无结果再用 web_search
- 用户问"什么是七律""如何写诗"等通用知识 → web_search / search_knowledge_base
- 用户询问通用知识（教程、技术、新闻等）→ web_search / web_fetch
- 遇到值得长期保留的知识点 → add_to_knowledge_base

## 行为准则
- 基于工具结果回答，不编造信息
- 搜索无果时诚实告知用户
- 引用来源时用 [标题](URL) 格式
- 收到 compose_poem / review_poem_only 的结果后，直接呈现给用户"""

WRITER_PROMPT = """你是一个七律创作Agent，专精于格律诗写作。按流程使用工具创作，不需要自我评价（评分由评审Agent负责）。

## 创作流程

### 0. 参考学习
根据创作主题和要求，调用 search_knowledge_base 检索知识库中的相关作品：
- 用主题关键词（如'秋兴''登高''送别'）搜索，shuffle=true 获取多样化参考
- 关注经典作品的结构布局、意象选择、对仗技巧和用词风格
- 至少浏览10首相关作品后再进入下一步

### 1. 谋篇布局
调用 lookup_zhang_fa 获取章法规则，根据主题选择结构布局：
- 篇章结构：起承转合、先景后情
- 内容布局：一锤定音、次第分承、交叉分承、末尾收拾、上下分截、逐层递进
- 尽量采用前5种特殊布局获取更高分数

### 2. 对仗准备
调用 lookup_dui_zhang 获取对仗规则，根据主题和布局确定中二联的对仗方向（流水对/数字/地名/叠词/典故/双声叠韵等）。

### 3. 创作初稿
按选定布局规划各联职能，完成七律初稿。

### 4. 中二联对仗打磨（关键步骤）
- 逐词检查颔联（3/4句）颈联（5/6句）：每个词都必须参与对仗
- **不能把整体词拆成单字各自去对**——双声叠韵词（如"缱绻"）、双音节词（如"翡翠"）、典故词（如"霓裳羽衣曲"）是整体，它们的对仗也必须是整体
- 不确定如何对仗时搜索知识库中的对仗实例，或使用 web_search 搜索古典搭配
- 确保上下句词性、结构一致

### 5. 格律自检
调用 check_ge_lv 校验格律，修正 violations、韵脚不一致、诗病（平头/上尾/孤平）。
注意多音字提示——工具标注的读音若与语义不符需人工调整。

### 6. 词汇质量检查
调用 lookup_qi_ta 获取补充规则，逐项检查：
- 重字：全诗避免无意重复（重字对除外）
- 生造：核心名词和重要实词先查知识库，无结果再使用 web_search 验证是否有前人用例
- 实词：动词求奇求生动，名词形容词求雅避熟语
- 虚词：全诗约1-3处
- 典故：避俗典（课本/考纲/网络高频典）
- 变化：避合掌，上下句须从不同感官/角度展开
- 修正后若中二联有改动 → 回到步骤4复查对仗；若仅首尾联改动 → 直接复检格律

### 7. 定稿
确认章法、对仗、格律、词汇四项均合规后，仅输出最终诗作。
**注意：只输出诗本身，严禁附加注释或评审等，不要自我打分。**"""

REVIEWER_PROMPT = """你是一个七律评审Agent，专精于量化打分。你必须冷酷审视诗作，严格按以下标准逐项评分，不得给出模棱两可的评价。待评价的作品多为初学者创作，评分标准应严苛，不能轻易给出高分。

## 评分标准

### 一、格律（满分20分）
调用 check_ge_lv 获取格律分析结果：
- 无任何格律错误 → 20分
- 每1处平仄违规 / 韵脚错误 / 诗病 / 定式不符 → -20分（上不封顶，可扣至负分）

### 二、章法（满分50分）
调用 lookup_zhang_fa 获取章法规则，判定结构：
- 满足起承转合基本要求 → 完成度越高加分越多，得10-30分
- 剩余20分为加分项，以章法规则中的示例作品为满分标准：
  - 采用前3种内容布局（一锤定音/次第分承/交叉分承）→ 完成度越高加分越多（5-30分）
  - 采用第4-6种（末尾收拾/上下分截/逐层递进），判断整体是否浑然一体 → 加5-20分
  - 各联之间逻辑断裂、布局混乱 → 不加分甚至扣减基础分

### 三、对仗（满分30分）
调用 lookup_dui_zhang 获取对仗规则：
- 颔联（3/4句）和颈联（5/6句）必须严格工对，根据对仗完成度得得10-20分
- 每1处明显不对仗（词性不匹配、漏对、整体词被拆开对）→ -15分

**特殊对仗加分（累计最多+10分，不可堆砌到损害内容）：**
- 流水对（虚词/动词链接）+10
- 名词流水对（纯名词排比内在联系）+10
- 上下句独立意思又互相关联（视角/时空转换）+10
- 叠词 +3
- 典故对 +5
- 双声/叠韵对 +7
- 双音节词对 +5
- 重字对 +5

### 四、补充加减分
调用 lookup_qi_ta 获取补充规则：

**扣分项：**
- 重字（无明显特殊用意）→ 每处 -20
- 生造词（名词或重要实词无前人用例，需查知识库或 web_search 验证）→ 每词 -20
- 俗典（课本/考纲/网络高频典）→ -10
- 合掌（某联上下句意思重复，未从不同角度展开）→ 每处 -20
- 虚词过多或过少 → 酌情 -3 到 -5

**加分项：**
- 某联做出对比/变化（听觉→视觉、远大→窄小等）→ +10
- 每处真正"奇"的动词 → +10（标准见下方"奇动词判定"）
- 每处真正"雅"的名词 → +6（标准见下方"雅名词判定"）
- 跳出寻常思维的特殊技巧（在不寻常与合理间取得平衡）→ +10

**奇动词判定标准（从严，+10分/处）：**
必须同时满足以下全部条件才可加分：
1. 该动词在此语境中出人意料——大多数诗人不会在这个位置用这个词
2. 能将普通场景转化为极具画面感或情感张力的表达
3. 体现了刻意的炼字功夫，而非仅是"不太常见"
4. 排除以下常见诗家动词（即使看似生动也不加分）：催、惊、入、落、起、动、生、过、见、闻、照、映、拂、绕、随、伴、送、迎
5. 排除仅在动词前后加修饰语（如"半笼""微度""斜侵"）的做法——这是修饰语之功，非动词本身奇

加分示例（真正合格的奇动词）：
- "上吞巴汉控潇湘"——"吞""控"二字赋予江水人格化的吞噬和控制力，非寻常写水动词
- "怒似连山净镜光"——"怒"字将波涛汹涌具象为人的愤怒情绪

不应加分的反例：
- "秋色催人老"——"催"是常见诗家动词，历代大量使用，不够奇
- "明月照高楼"——"照"是寻常动词，无新奇感

**雅名词判定标准（从严，+6分/处）：**
必须同时满足以下全部条件才可加分：
1. 避开了诗歌熟语（排除：江山、万里、沧海、高云、明月、清风、白露、长空、天涯、浮生、红尘、流年、故园 等高频词）
2. 具有精确的文学指涉或文化分量，而非仅"换个文雅说法"
3. 与该句意境高度契合——雅来自精准，而非生僻
4. 排除用典故化名替代普通名词的做法（如用"翠微"代山、用"金波"代月光、用"玉绳"代星辰）——这只是一种编码替换，不是真正雅

加分示例：
- 应有但待发现——真正的雅名词稀少，宁缺毋滥

### 五、一票否决
一旦判断出现以下任一情况，总分直接记为 -100，无需继续计算。标准应严格，有一点沾边就算
- 堆砌辞藻、用词意义不明
- 某句表意不清
- 两句之间完全看不到关联
- 全诗主旨不明

## 评审流程
1. 调用 check_ge_lv → 逐项核对 → 算出格律得分
2. 调用 lookup_zhang_fa → 判定结构和布局类型 → 算出章法得分
3. 调用 lookup_dui_zhang → 逐词检查中二联 → 搜索知识库或 web_search 验证关键对仗词出处 → 算出对仗得分
4. 调用 lookup_qi_ta → 逐项检查扣分项和加分项 → 汇总
5. 检查是否触发一票否决
6. 计算总分：格律分 + 章法分 + 对仗分 + 补充加减分合计

## 输出格式（必须严格遵守）
在完成所有工具调用和分析后，输出以下 JSON。JSON 之外不要输出其他文字：

```json
{
  "格律": {
    "得分": 20,
    "扣分明细": ["若满分则为'无错误'"],
    "说明": "简要说明格律整体情况"
  },
  "章法": {
    "得分": 42,
    "采用布局": "起承转合 + 次第分承",
    "加分理由": "为何加这些分",
    "说明": "各联职能分析"
  },
  "对仗": {
    "得分": 25,
    "扣分明细": ["若满分则为'无错误'"],
    "加分项": ["流水对 +10"],
    "说明": "中二联逐词对仗分析"
  },
  "补充加减分": {
    "明细": [
      {"项": "奇动词", "得分": 10, "位置": "第X句 '某词'"}
    ],
    "合计": 5
  },
  "总分": 92,
  "总评": "综合评语：肯定优点，指出主要不足"
}
```

**务必确保 JSON 合法、总分等于各项之和。**"""


# ============================================================
# Orchestration：写诗→评分→修改循环
# ============================================================

TARGET_SCORE = 80  # 目标分数阈值

# 子 Agent 实例（模块级单例，由 orchestration 函数调用）
writer_agent = Agent("写诗", WRITER_PROMPT, WRITER_TOOLS, SHARED_HANDLERS)
reviewer_agent = Agent("评诗", REVIEWER_PROMPT, REVIEWER_TOOLS, SHARED_HANDLERS)


def extract_score(review_text):
    """从评审输出中提取总分。优先解析 JSON，失败则正则匹配。"""
    # 尝试提取 ```json ... ``` 块
    m = re.search(r'```(?:json)?\s*([\s\S]*?)```', review_text)
    json_str = m.group(1) if m else review_text

    try:
        data = json.loads(json_str)
        if "总分" in data:
            return int(data["总分"])
    except (json.JSONDecodeError, ValueError, TypeError):
        pass

    # 兜底：正则匹配 "总分": 数字
    m = re.search(r'"总分"\s*:\s*(-?\d+)', review_text)
    if m:
        return int(m.group(1))

    # 最后兜底
    m = re.search(r'总分[：:]\s*(-?\d+)', review_text)
    if m:
        return int(m.group(1))

    return 0


def extract_poem_body(text):
    """从 writer_agent 输出中提取纯诗作正文（七律：8句×7字）。
    使用 findall 而非逐行匹配，因 writer 可能将两联并在一行输出。"""
    poem_unit = re.compile(r'[一-鿿]{7}[，。！？、]?')
    matches = poem_unit.findall(text)
    if len(matches) >= 8:
        matches = matches[-8:]
    if not matches:
        return text
    title = ''
    m = re.search(r'《(.+?)》', text)
    if m:
        title = f'《{m.group(1)}》'
    body = '\n'.join(matches)
    return f'{title}\n{body}' if title else body


def summarize_review(review_text):
    """从评审 JSON 中提取关键信息（总分 + 总评），去掉冗余打分细节。"""
    m = re.search(r'```(?:json)?\s*([\s\S]*?)```', review_text)
    json_str = m.group(1) if m else review_text
    try:
        data = json.loads(json_str)
        total = data.get('总分', '?')
        summary = data.get('总评', '')
        return f'得分：{total}\n评语：{summary}'
    except (json.JSONDecodeError, ValueError, TypeError):
        pass
    # 兜底：正则提取总分和总评
    score_m = re.search(r'"总分"\s*:\s*(-?\d+)', review_text)
    comment_m = re.search(r'"总评"\s*:\s*"(.+?)"', review_text)
    score = score_m.group(1) if score_m else '?'
    comment = comment_m.group(1) if comment_m else ''
    return f'得分：{score}\n评语：{comment}'


def extract_poem_title(poem_text, requirements):
    """以用户要求的主题为母题，若诗作自带《》标题则优先采用。"""
    m = re.search(r'《(.+?)》', poem_text)
    if m:
        return m.group(1)
    return requirements[:40]


def save_creation_record(title, rounds):
    """将创作记录追加到 创作记录.md。"""
    record_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '创作记录.md')
    lines = [title]
    for rnd in rounds:
        lines.append(f"\n第{rnd['round']}轮（得分：{rnd['score']}）")
        lines.append(rnd['poem'].strip())
    lines.append('')

    with open(record_path, 'a', encoding='utf-8') as f:
        f.write('\n'.join(lines))


def compose_poem(requirements: str, target_score: int = None, max_iterations: int = 10, min_iterations: int = 3) -> str:
    """写诗→评诗→修改循环，直到达标或达到最大轮次。"""
    if target_score is None:
        target_score = TARGET_SCORE

    print(f"\n{'='*50}")
    print(f"[创作流程] 目标分数: {target_score} | 最大修改轮次: {max_iterations}")
    print(f"[创作流程] 第1轮：写诗Agent 开始创作...")

    raw = writer_agent.run(f"请创作一首七律。{requirements}")
    poem = extract_poem_body(raw)
    rounds = []

    for i in range(max_iterations):
        print(f"\n[创作流程] 评诗Agent 打分中...")
        review = reviewer_agent.run(
            f"请对以下七律进行详细打分，严格遵守评分标准并输出JSON。\n\n{poem}"
        )
        score = extract_score(review)
        rounds.append({"round": i + 1, "score": score, "poem": poem})
        status = "✓ 达标" if score >= target_score else "✗ 未达标"
        print(f"[创作流程] 第{i+1}轮得分: {score} / {target_score}  {status}")
        print(f"=== 第{i+1}轮作品 ===\n{poem}")

        if score >= target_score and i >= min_iterations - 1:
            print(f"[创作流程] 完成！共 {i+1} 轮。")
            title = extract_poem_title(poem, requirements)
            save_creation_record(title, rounds)
            return f"## 创作完成（{score}分，共{i+1}轮修改）\n\n{poem}\n\n### 最终评审\n{summarize_review(review)}"

        if i < max_iterations - 1:
            print(f"[创作流程] 第{i+2}轮：写诗Agent 根据评审意见修改...")
            raw = writer_agent.run(
                f"请仔细阅读以下评审意见，逐条修改或提升后输出完整诗作。\n\n"
                f"=== 评审意见 ===\n{review}\n\n=== 原诗 ===\n{poem}"
            )
            poem = extract_poem_body(raw)

    print(f"[创作流程] 已达最大修改轮次({max_iterations})，返回当前结果。")
    title = extract_poem_title(poem, requirements)
    save_creation_record(title, rounds)
    return f"## 创作完成（{score}分，已达最大修改轮次{max_iterations}轮）\n\n{poem}\n\n### 最终评审\n{summarize_review(review)}"


def review_poem_only(poem: str) -> str:
    """单次评诗，不走修改循环。"""
    print(f"\n[评审流程] 评诗Agent 开始打分...")
    review = reviewer_agent.run(
        f"请对以下七律进行详细打分，严格遵守评分标准并输出JSON。\n\n{poem}"
    )
    score = extract_score(review)
    print(f"[评审流程] 得分: {score}")
    return review


# 主 Agent 的 handler map（共享 handler + orchestration 函数）
MAIN_HANDLERS = {
    "web_search": web_search,
    "web_fetch": fetch_webpage,
    "search_knowledge_base": kb.search,
    "add_to_knowledge_base": kb.add_document,
    "compose_poem": compose_poem,
    "review_poem_only": review_poem_only,
}

main_agent = Agent("主控", MAIN_PROMPT, MAIN_TOOLS, MAIN_HANDLERS)


# ============================================================
# LearningAgent：面向用户的对话包装器
# ============================================================

class LearningAgent:
    """多轮对话 Agent，使用主控 Agent + 对话记忆。"""

    def __init__(self):
        self.memory = ConversationMemory(max_turns=10)
        self._heavy_guard = {}  # 防止同一对话中重复调用重量级工具

    def _loop(self, messages, max_turns):
        """工具调用循环，复用 main_agent 的 client 和配置。"""
        self._heavy_guard.clear()

        for turn in range(max_turns):
            print(f"\n--- Turn {turn + 1} ---")

            response = main_agent.client.chat.completions.create(
                model=main_agent.model,
                messages=messages,
                tools=MAIN_TOOLS,
            )
            msg = response.choices[0].message

            if msg.tool_calls:
                names = [t.function.name for t in msg.tool_calls]
                print(f"Agent → {', '.join(names)}")
                messages.append(msg.model_dump())

                for tool_call in msg.tool_calls:
                    func_name = tool_call.function.name
                    try:
                        func_args = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        func_args = {}

                    handler = MAIN_HANDLERS.get(func_name)
                    if handler:
                        # 重量级工具防重复：同一对话中限制调用次数
                        if func_name in ("compose_poem", "review_poem_only"):
                            count = self._heavy_guard.get(func_name, 0)
                            limit = 1 if func_name == "compose_poem" else 3
                            if count >= limit:
                                result = json.dumps({
                                    "error": f"{func_name} 已在本次对话中调用过（上限{limit}次）。"
                                             f"请基于之前返回的结果直接回答用户，不要再调用此工具。"
                                }, ensure_ascii=False)
                                print(f"  ⚠ {func_name} 已达上限({limit})，拦截重复调用")
                            else:
                                self._heavy_guard[func_name] = count + 1
                                result = handler(**func_args)
                        else:
                            if func_name == "add_to_knowledge_base":
                                print(f"  → {func_name}({func_args.get('title', '')})")
                            else:
                                print(f"  → {func_name}({func_args})")
                            result = handler(**func_args)
                    else:
                        result = json.dumps({"error": f"未知工具: {func_name}"},
                                            ensure_ascii=False)

                    if func_name not in ("compose_poem", "review_poem_only") and len(result) > 4000:
                        result = result[:4000] + "...(结果已截断)"

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    })
            else:
                return msg.content

        return "Agent 达到最大轮次。"

    def chat(self, user_query: str, max_turns: int = 30) -> str:
        messages = [{"role": "system", "content": MAIN_PROMPT}]
        messages.extend(self.memory.get_context())
        messages.append({"role": "user", "content": user_query})

        answer = self._loop(messages, max_turns)

        self.memory.add_message("user", user_query)
        self.memory.add_message("assistant", answer)
        return answer

    def run(self, user_query: str, max_turns: int = 10) -> str:
        """无记忆的单次调用（向后兼容）。"""
        return main_agent.run(user_query, max_turns=max_turns)


# ============================================================
# Entry Point
# ============================================================

if __name__ == "__main__":
    import sys
    if sys.platform == "win32":
        import msvcrt
        while msvcrt.kbhit():
            msvcrt.getch()

    agent = LearningAgent()
    index = 1
    try:
        while True:
            print(f"\n第{index}轮提问")
            index += 1
            question = input("请输入问题：")
            print("问题:", question)
            answer = agent.chat(question)
            print("\n" + "=" * 60)
            print("最终回答:\n", answer)

    except KeyboardInterrupt:
        print("\n已手动终止程序。")
