"""
测试 KnowledgeBase 在 Agent 中的集成是否正常。
分三层：
  1. 管道测试 — 不依赖 LLM，直接验证工具注册和调用链路
  2. 存储测试 — 验证 add_document 的边界情况
  3. 对话测试 — 用真实 LLM 验证完整流程（保存 → 检索）
"""
import sys
import json

# ── 第1层：管道测试 ──
print("=" * 60)
print("第1层：管道测试（不调用 LLM）")
print("=" * 60)

from agent import AVAILABLE_TOOLS, TOOL_DEFINITIONS, kb

# 1.1 工具是否注册
assert "search_knowledge_base" in AVAILABLE_TOOLS, "❌ search_knowledge_base 未注册"
assert "add_to_knowledge_base" in AVAILABLE_TOOLS, "❌ add_to_knowledge_base 未注册"
print("✅ 两个 KB 工具均已注册到 AVAILABLE_TOOLS")

# 1.2 Tool Schema 是否定义
tool_names = [t["function"]["name"] for t in TOOL_DEFINITIONS]
assert "search_knowledge_base" in tool_names, "❌ schema 中缺少 search_knowledge_base"
assert "add_to_knowledge_base" in tool_names, "❌ schema 中缺少 add_to_knowledge_base"
print("✅ 两个 KB 工具的 JSON Schema 均已定义")

# 1.3 调用链路：模拟 LLM 返回的 tool_call
test_query = "Python 是谁创建的？"
search_func = AVAILABLE_TOOLS["search_knowledge_base"]
result = search_func(query=test_query)
assert isinstance(result, str), f"❌ search 应返回 str，实际返回 {type(result)}"
assert len(result) > 0, "❌ search 返回了空字符串"
print(f"✅ search_knowledge_base 调用成功，返回 {len(result)} 字符")

# 1.4 add_document 调用链路（含返回值检查）
add_func = AVAILABLE_TOOLS["add_to_knowledge_base"]
add_result = add_func(
    title="集成测试",
    content="这是一条测试知识。\n\n用于验证知识库写入管道是否正常。",
    source="test_kb_integration.py"
)
assert isinstance(add_result, str), f"❌ add_document 应返回 str，实际返回 {type(add_result)}"
assert "已保存" in add_result, f"❌ 返回值不含成功提示: {add_result}"
print(f"✅ add_to_knowledge_base 调用成功: {add_result}")

# 1.5 验证写入后能立即检索到
verify_result = search_func(query="集成测试")
assert "集成测试" in verify_result or "测试知识" in verify_result, \
    f"❌ 刚写入的内容检索不到: {verify_result[:100]}"
print("✅ 写入后立即可检索（写后读一致性通过）")

print()

# ── 第2层：存储边界测试 ──
print("=" * 60)
print("第2层：存储边界测试")
print("=" * 60)

# 2.1 空内容
empty_result = add_func(title="空测试", content="", source="test")
assert "错误" in empty_result or "空" in empty_result, \
    f"❌ 空内容应返回错误提示，实际: {empty_result}"
print("✅ 空内容被正确拒绝")

# 2.2 纯空白内容
blank_result = add_func(title="空白测试", content="   \n\n   \n\n  ", source="test")
assert "错误" in blank_result or "空" in blank_result, \
    f"❌ 纯空白应返回错误提示，实际: {blank_result}"
print("✅ 纯空白内容被正确拒绝")

# 2.3 source 参数可选
optional_result = add_func(title="无来源测试", content="测试 source 参数可选。")
assert "已保存" in optional_result, f"❌ source 缺失时应正常保存: {optional_result}"
print("✅ source 参数可选，不传也能正常保存")

print()

# ── 第3层：LLM 端到端测试 ──
print("=" * 60)
print("第3层：LLM 端到端测试")
print("=" * 60)

from agent import LearningAgent

agent = LearningAgent()

# 3.1 先直接往 KB 里塞一条带唯一标记的内容，让 agent 去搜
unique_marker = "ZXCVBNM2024_UNIQUE_TEST_MARKER"
kb.add_document(
    title="唯一标记测试文档",
    content=f"测试标记：{unique_marker}。这段内容用于验证 Agent 是否会主动搜索知识库。",
    source="test"
)

# 3.2 问一个只有 KB 中有答案的问题
print("\n--- 测试：Agent 搜索知识库 ---")
question = f"请搜索知识库，告诉我 {unique_marker} 代表什么含义？"
print(f"用户问题: {question}")
answer = agent.chat(question)
print(f"最终回答:\n{answer}")

if unique_marker in answer or "测试标记" in answer or "测试文档" in answer:
    print("✅ Agent 成功搜索并引用了知识库内容")
else:
    print("⚠️  Agent 未明确引用知识库内容（可能是模型行为差异）")

# 3.3 测试 Agent 主动保存
print("\n--- 测试：Agent 主动保存到知识库 ---")
save_question = "我刚才学到了 Python 的 GIL（全局解释器锁）只允许一个线程执行 Python 字节码，这导致多线程在 CPU 密集型任务上无法利用多核。请帮我把这个知识点保存到知识库。"
print(f"用户问题: {save_question}")
answer2 = agent.chat(save_question)
print(f"最终回答:\n{answer2}")

# 验证是否真的存进去了
verify2 = kb.search("GIL 全局解释器锁")
if "GIL" in verify2 or "全局解释器" in verify2:
    print("✅ Agent 已成功将 GIL 知识点保存到知识库")
else:
    print("⚠️  Agent 可能未保存（可能是模型行为差异），当前检索结果:")
    print(f"   {verify2[:200]}")

print()
print("=" * 60)
print("测试完成")
print("=" * 60)
