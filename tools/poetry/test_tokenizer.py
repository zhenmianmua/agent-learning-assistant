"""精确测试 all-MiniLM-L6-v2 tokenizer 对中文字符的支持"""
from sentence_transformers import SentenceTransformer
import numpy as np

model = SentenceTransformer("all-MiniLM-L6-v2")
tok = model.tokenizer

# 测试具体字符
chars = ["雪", "酒", "秋", "山", "春", "风", "月", "花", "人", "水", "我", "你", "的", "是", "中", "国", "龙", "龘"]
print("=== 各字符的 token IDs ===")
for c in chars:
    ids = tok.encode(c, add_special_tokens=False)
    unk_id = tok.unk_token_id
    is_unk = all(t == unk_id for t in ids) if ids else False
    token_str = [tok.convert_ids_to_tokens(i) for i in ids]
    print(f"  '{c}': ids={ids}, tokens={token_str}, is_unk={is_unk}")

# 直接比较字符的嵌入向量
print("\n=== 两两余弦相似度 ===")
test_chars = ["雪", "酒", "秋", "山", "风", "月"]
embs = model.encode(test_chars)
for i in range(len(test_chars)):
    for j in range(i+1, len(test_chars)):
        sim = np.dot(embs[i], embs[j])
        equal = sim > 0.9999
        print(f"  '{test_chars[i]}' vs '{test_chars[j]}': cosine={sim:.4f} {'★相同' if equal else ''}")

# 测试实际查询场景：搜诗歌文本
print("\n=== 模拟 KB 查询 ===")
poem_lines = [
    "春山无伴独相求",  # 含"山"
    "伐木丁丁山更幽",  # 含"山"
    "鱼吹细浪摇歌扇",  # 含"扇"等
]
line_embs = model.encode(poem_lines)
query_embs = model.encode(["雪", "酒", "山", "秋"])

for q, q_emb in zip(["雪", "酒", "山", "秋"], query_embs):
    print(f"查询 '{q}':")
    for line, l_emb in zip(poem_lines, line_embs):
        sim = np.dot(q_emb, l_emb)
        print(f"  vs '{line}': cosine={sim:.4f}")
