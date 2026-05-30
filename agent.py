import json
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL
from tools.web_search import web_search
from tools.web_fetch import fetch_webpage
from tools.knowledge_base import KnowledgeBase
from memory import ConversationMemory

# 初始化知识库（全局单例，启动时加载模型）
kb = KnowledgeBase()

# 注册所有可用工具
AVAILABLE_TOOLS = {
    "web_search": web_search,
    "web_fetch": fetch_webpage,
    "search_knowledge_base": kb.search,
    "add_to_knowledge_base": kb.add_document,
}

# 工具的 JSON Schema 定义（告诉LLM）
# 原则：每个工具的 description 自包含使用场景和技巧，SYSTEM_PROMPT 只保留全局行为准则
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "搜索互联网获取最新信息，通常作为第一步工具使用。"
                           "场景：需要查找教程、论文、技术文档、新闻等实时信息时调用。"
                           "技巧：用英文技术关键词更精准，多关键词用空格分隔。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词，优先使用英文技术词汇，空格分隔",
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_fetch",
            "description": "抓取指定URL的网页正文，用于深入阅读 web_search 结果中的高价值链接。"
                           "在 web_search 之后使用，不要直接对未知URL调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "从 web_search 结果中选取的URL",
                    }
                },
                "required": ["url"],
            },
        },
    },
    {
    "type": "function",
    "function": {
        "name": "search_knowledge_base",
        "description": "搜索本地知识库（包含用户保存的学习笔记、简历、技术文档等）。当问题涉及用户的个人信息或保存的资料时使用。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索查询"}
            },
            "required": ["query"],
        },
    },
},
{
    "type": "function",
    "function": {
        "name": "add_to_knowledge_base",
        "description": "将重要知识保存到本地知识库，供未来检索复用。使用时机："
                       "（1）用户明确要求记住某些内容；"
                       "（2）搜索结果中包含值得长期保留的知识点（教程、最佳实践、关键概念等）；"
                       "（3）用户分享了自己的背景、偏好、项目信息等。"
                       "不要滥用——只保存确实有长期价值的内容。",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "文档标题，简洁描述主题"},
                "content": {"type": "string", "description": "要保存的知识内容，建议按段落组织"},
                "source": {"type": "string", "description": "信息来源，如URL或'用户对话'"},
            },
            "required": ["title", "content"],
        },
    },
}
]

SYSTEM_PROMPT = """你是一个智能学习助手Agent。

## 行为准则
- 基于搜索结果回答，不编造信息
- 搜索无果时诚实告知用户
- 遇到有价值的知识点（教程、最佳实践、用户背景等），主动调用 add_to_knowledge_base 保存

## 回答格式
- 引用来源时用 [标题](URL) 格式
"""


class LearningAgent:
    def __init__(self):
        self.client = OpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL,
        )
        self.memory = ConversationMemory(max_turns=10)
    
    def chat(self, user_query: str, max_turns: int = 20) -> str:
        """支持多轮对话的 chat 方法"""
        # 构建完整的 messages（系统提示 + 历史 + 新问题）
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(self.memory.get_context())
        messages.append({"role": "user", "content": user_query})

        # Agent 循环（同 run 方法，但用 messages 而非新列表）
        for turn in range(max_turns):
            print(f"\n--- Turn {turn + 1} ---")
            response = self.client.chat.completions.create(
                model="deepseek-v4-flash",
                messages=messages,
                tools=TOOL_DEFINITIONS,
            )
            msg = response.choices[0].message

            if msg.tool_calls:
                print(f"Agent 决定调用 {len(msg.tool_calls)} 个工具")
                messages.append(msg.model_dump())

                for tool_call in msg.tool_calls:
                    func_name = tool_call.function.name
                    func_args = json.loads(tool_call.function.arguments)

                    
                    if func_name == 'add_to_knowledge_base':
                        print(f"  → {func_name}({func_args['title']})")
                    else:
                        print(f"  → {func_name}({func_args})")

                    # 执行工具
                    tool_func = AVAILABLE_TOOLS.get(func_name)
                    if tool_func:
                        result = tool_func(**func_args)
                    else:
                        result = json.dumps({"error": f"未知工具: {func_name}"})

                    # 截断过长的结果（防止token超限）
                    if len(result) > 4000:
                        result = result[:4000] + "...(结果已截断)"

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    })

            # 情况2：LLM 直接回答（不再调用工具）
            else:
                # 保存到记忆
                self.memory.add_message("user", user_query)
                self.memory.add_message("assistant", msg.content)
                return msg.content

        return "Agent 达到最大搜索轮次。"

    def run(self, user_query: str, max_turns: int = 10) -> str:
        """
        运行 Agent 主循环

        Args:
            user_query: 用户问题
            max_turns: 最大轮次（防止无限循环） 
            调小了容易无法成功结束，即最后那个return

        Returns:
            Agent 的最终回答
        """
        temp_memory = ConversationMemory()
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_query},
        ]

        for turn in range(max_turns):
            print(f"\n--- Turn {turn + 1} ---")

            response = self.client.chat.completions.create(
                model="deepseek-v4-flash",
                messages=messages,
                tools=TOOL_DEFINITIONS,
            )

            msg = response.choices[0].message

            # 情况1：LLM 想调用工具
            if msg.tool_calls:
                print(f"Agent 决定调用 {len(msg.tool_calls)} 个工具")
                messages.append(msg.model_dump())

                for tool_call in msg.tool_calls:
                    func_name = tool_call.function.name
                    func_args = json.loads(tool_call.function.arguments)

                    if func_name == 'add_to_knowledge_base':
                        print(f"  → {func_name}({func_args['title']})")
                    else:
                        print(f"  → {func_name}({func_args})")

                    # 执行工具
                    tool_func = AVAILABLE_TOOLS.get(func_name)
                    if tool_func:
                        result = tool_func(**func_args)
                    else:
                        result = json.dumps({"error": f"未知工具: {func_name}"})

                    # 截断过长的结果（防止token超限）
                    if len(result) > 4000:
                        result = result[:4000] + "...(结果已截断)"

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    })

            # 情况2：LLM 直接回答（不再调用工具）
            else:
                print('已经可以回答，不需要调用工具。')
                return msg.content

        # 达到最大轮次仍未结束
        return "Agent 达到最大搜索轮次，但仍未找到满意答案。请尝试缩小问题范围。"


if __name__ == "__main__":
    import sys
    # 清除 VSCode 终端在启动 Python 前发送的 conda activate 等命令残留
    if sys.platform == "win32":
        import msvcrt
        while msvcrt.kbhit():
            msvcrt.getch()

    agent = LearningAgent()
    index = 1
    try:
        while True:
            print('第'+str(index)+'轮提问')
            index+=1
            question = input("请输入问题：")
            print("问题:", question)
            answer = agent.chat(question)
            print("\n" + "=" * 60)
            print("最终回答:\n", answer)

    except KeyboardInterrupt:
        print("已手动终止程序。")
    