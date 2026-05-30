from openai import OpenAI
import json
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

# 调用6步走：定义tool，发送请求，检查决定（是否需要以及调用哪个），执行tool，结果返回LLM，生成最终回答

# 1. 定义工具（告诉LLM你可以调用什么函数）
tools = [
    {
        "type": "function",
        # 工具类型为函数，deepseek目前只支持这个，其它的还有web_search_preview之类的
        "function": {
            "name": "get_current_weather",
            "description": "获取指定城市的当前天气",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，如 Beijing",
                    }
                },
                "required": ["city"],
            },
        },
    }
]

# 2. 发送请求（LLM决定是否调用工具）
messages = [{"role": "user", "content": "北京今天天气怎么样？"}]

response = client.chat.completions.create(
    model="deepseek-v4-flash",
    messages=messages,
    tools=tools,
    # 相较于之前的，传入tool参数后LLM会判断是否需要调用，当然现在没有直接执行
)

# 3. 检查LLM的决定
msg = response.choices[0].message
print("LLM 回复类型:", "tool_calls" if msg.tool_calls else "text")

if msg.tool_calls:
    for tool_call in msg.tool_calls:
        func_name = tool_call.function.name
        func_args = json.loads(tool_call.function.arguments)
        print(f"LLM 想调用: {func_name}({func_args})")

        # 4. 你执行真正的函数（这里用假数据模拟）
        if func_name == "get_current_weather":
            fake_result = f"{func_args['city']}：晴天，25°C，微风"
            print(f"函数执行结果: {fake_result}")

            # 5. 把结果回传给LLM，让它生成最终回答
            messages.append(msg.model_dump())  # LLM的tool_call消息
            # 这里本质上是在添加assistant角色，assistant 消息可以没有文字，只有tool_call
            # 想添加带文字的（上下文）也行：
            # assistant_reply = response.choices[0].message
            # messages.append({"role": "assistant", "content": assistant_reply.content})
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": fake_result,
            })
            # 这里就是在添加tool的role以及结果

    # 6. LLM生成最终的自然语言回答
    final_response = client.chat.completions.create(
        model="deepseek-v4-flash",
        messages=messages,
    )
    print("\n最终回答:", final_response.choices[0].message.content)