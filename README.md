# Agent Learning Assistant — 古诗创作与学习助手

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

基于 DeepSeek API 与 Function Calling 的智能学习助手，支持通用知识检索与**七言律诗创作、评审、修改闭环**。采用三 Agent 协作架构，内置 18 位诗人全集知识库（~38,000 句），集成平水韵查询、格律校验、章法参考、对仗规则、词汇质量检查等完整古诗写作工具链。

## 核心能力

### 通用助手

- **自主工具调用**：LLM 自行判断何时搜索、抓取或查询知识库
- **联网搜索**：DuckDuckGo 实时信息检索
- **网页抓取**：抓取并解析网页正文，支持 5 个 UA 轮换 + 随机延迟
- **对话记忆**：滑动窗口上下文管理，多轮对话保持连贯
- **本地知识库 (RAG)**：ChromaDB + Sentence Transformers 语义检索

### 古诗创作（七律专用）

- **三 Agent 协作架构**：主控 Agent（路由调度）→ 写诗 Agent（创作）→ 评诗 Agent（量化打分），写诗→评诗→修改自动循环直至达标
- **18 位诗人知识库**：杜甫、李白、苏轼、陆游、白居易、韩愈、黄庭坚、陶渊明、谢灵运、谢朓、鲍照、阮籍、曹植、王维、孟浩然、李商隐、杜牧、元好问 全集，按句粒度存储（~38K 条目），支持语义检索
- **平水韵查询**：单字查平仄与韵部、韵部名查字表，覆盖 106 韵部 4352 字映射，支持 CJK 扩展区汉字
- **格律校验**：七律句式匹配（含 C' 拗句）、逐字平仄违规检测、韵脚一致性（含首句借韵/孤雁出群格）、诗病检测（平头/上尾/孤平）、多音字标注
- **章法参考**：篇章结构（起承转合、先景后情）+ 内容布局（一锤定音、次第分承、交叉分承、末尾收拾、上下分截、逐层递进）
- **对仗规则**：10 种对仗类型（流水对、叠词、典故、双声叠韵、双音节词、并列名词、虚词、重字对等），附加分标准
- **词汇质量检查**：重字检测、生造词验证、动词/名词/虚词/典故质量评估、合掌检测
- **量化评分体系**：格律 20 + 章法 50 + 对仗 30 + 补充加减分，一票否决机制，奇动词/雅名词从严判定

## 架构

```text
用户输入 → 主控 Agent (路由调度)
              ├─ 通用问题 → web_search / web_fetch / search_knowledge_base
              ├─ 七律创作 → 写诗 Agent → 评诗 Agent → 循环修改至达标(≥80分)
              └─ 七律评审 → 评诗 Agent → 量化打分 JSON
                                  ↕
                         Conversation Memory
                                  ↕
                     Knowledge Base (ChromaDB RAG)
```

## 项目结构

```text
agent-learning-assistant/
├── agent.py                          # Agent 核心：三 Agent 定义 + 协作编排 + 对话入口
├── memory.py                         # 对话记忆系统
├── config.py                         # API Key 与环境变量加载
├── tools/
│   ├── __init__.py
│   ├── web_search.py                 # DuckDuckGo 搜索
│   ├── web_fetch.py                  # 网页正文提取（UA 轮换 + 延迟）
│   ├── knowledge_base.py             # ChromaDB 知识库（语义检索 + 全文还原 + 随机采样）
│   └── poetry/
│       ├── __init__.py
│       ├── corpus_builder.py         # 诗集导入工具（18 位诗人 → 知识库）
│       ├── rhyme/loader.py           # 平水韵查询（106 韵部 × 4352 字）
│       ├── ge_lv.py                  # 七律格律校验（句式/平仄/押韵/诗病）
│       ├── zhang_fa.py               # 章法规则返回
│       ├── dui_zhang.py              # 对仗规则返回
│       ├── qi_ta.py                  # 补充规则返回（重字/生造/典故/合掌等）
│       ├── rules/                    # 规则文档（格律/章法/对仗/其它）
│       └── data/                     # 18 位诗人全集（.md）
├── sentence-transformersparaphrase-multilingual-MiniLM-L12-v2/  # 本地嵌入模型
├── kb_data/                          # ChromaDB 持久化存储
├── 01_basic_chat.py                  # 教程：基础 DeepSeek API 对话
├── 02_first_tool_call.py             # 教程：首个 Function Calling 示例
├── test_agent.py                     # Agent 集成测试
├── requirements.txt                  # Python 依赖
└── README.md
```

## 快速开始

### 环境要求

- Python 3.10+
- [DeepSeek API Key](https://platform.deepseek.com/)

### 安装

```bash
git clone <repo-url>
cd agent-learning-assistant

pip install -r requirements.txt
```

### 配置

在项目根目录创建 `.env` 文件：

```ini
DEEPSEEK_API_KEY=sk-your-api-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

### 使用

**交互式对话（支持记忆 + 知识库 + 古诗创作）：**

```bash
python agent.py
```

**构建知识库（导入 18 位诗人全集）：**

```bash
python tools/poetry/corpus_builder.py
```

对话示例：

```text
请输入问题：帮我写一首关于秋日登高的七律
问题: 帮我写一首关于秋日登高的七律

[创作流程] 目标分数: 80 | 最大修改轮次: 10
[创作流程] 第1轮：写诗Agent 开始创作...
[创作流程] 评诗Agent 打分中...
[创作流程] 第1轮得分: 65 / 80  ✗ 未达标
[创作流程] 第2轮：写诗Agent 根据评审意见修改...
...
[创作流程] 完成！共 3 轮。

最终回答:
## 创作完成（85分，共3轮修改）
（诗作 + 详细评审）
```

**单轮调用（无记忆）：**

```python
from agent import main_agent
print(main_agent.run("什么是七言律诗？"))
```

## 技术栈

| 组件 | 技术 | 用途 |
| --- | --- | --- |
| LLM | DeepSeek API (deepseek-v4-flash) | Function Calling, 推理 |
| SDK | openai | OpenAI 兼容 API 客户端 |
| 搜索 | ddgs (DuckDuckGo) | 免费联网搜索 |
| 网页抓取 | requests + BeautifulSoup4 | 网页正文提取 |
| 嵌入模型 | Sentence Transformers (paraphrase-multilingual-MiniLM-L12-v2) | 中文语义向量化 |
| 向量数据库 | ChromaDB | 本地持久化向量存储 |
| 配置 | python-dotenv | 环境变量管理 |

## License

MIT
