from collections import deque
from datetime import datetime


class ConversationMemory:
    """管理对话历史的记忆系统"""

    def __init__(self, max_turns: int = 10):
        """
        Args:
            max_turns: 保留的最近对话轮数（1轮 = 1问1答+工具调用）
        """
        self.messages = []
        self.max_turns = max_turns

    def add_message(self, role: str, content: str):
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        })

    def get_context(self) -> list[dict]:
        """获取用于 LLM 调用的上下文（不含时间戳）"""
        return [{"role": m["role"], "content": m["content"]}
                for m in self.messages]

    def summarize_old_turns(self, llm_client) -> str:
        """
        当对话过长时，对较早的轮次做摘要压缩
        """
        if len(self.messages) <= self.max_turns * 2:
            return ""

        # 取较早的消息让LLM做摘要
        old_msgs = self.messages[:-self.max_turns * 2]
        old_text = "\n".join(
            f"[{m['role']}]: {m['content'][:300]}" for m in old_msgs
        )

        response = llm_client.chat.completions.create(
            model="deepseek-v4-flash",
            messages=[{
                "role": "user",
                "content": f"请将以下对话历史压缩为一段简短摘要（100字以内）：\n\n{old_text}"
            }],
        )
        summary = response.choices[0].message.content

        # 替换旧消息为摘要
        self.messages = [
            {"role": "system", "content": f"[历史对话摘要]: {summary}",
             "timestamp": datetime.now().isoformat()}
        ] + self.messages[-self.max_turns * 2:]

        return summary