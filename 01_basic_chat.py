from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

client = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL,
)
# 创建了一个客户端实例，OpenAI库定义的，密钥用于身份认证，url指向基础地址

response = client.chat.completions.create( # 发起一次对话请求的接口
    model="deepseek-v4-flash", # 指定的对话模型
    messages=[ # 构建对话上下文
        {"role": "system", "content": "你是一个有用的学习助手。"},
        # 系统消息，设定AI行为角色和基调。最好只有1条以免冲突
        {"role": "user", "content": "什么是Transformer？请用三句话说清楚。"},
        # {"role": "user", "content": "介绍一下你自己"},
        # 用户消息，可以有多条
        # 除了这俩之外，还可以有tool/assistant两种role，见02
    ],
    temperature=0.7, # 0-2范围内取值，0则完全固定，2则变化多端
    # n = 2, 可以设定返回多条候选回复，但deepseek目前只支持1条
)

for i, choice in enumerate(response.choices):
    print(f"=== 候选 {i+1} ===")
    print(choice.message.content)
    print(choice.message) # 还包含了思考过程、要不要调用tool等一系列参数
    print()
# 因为实际只支持一条，所以print(response.choices[0].message.content)