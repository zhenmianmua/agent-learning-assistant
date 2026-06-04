"""深入诊断 SentenceTransformer"""
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

# 用完全不同的文本测试
texts = ["a", "b", "snow", "wine", "你好", "再见", "a very long sentence about machine learning and deep neural networks"]
embs = model.encode(texts)

print("=== 逐对比较 ===")
for i in range(len(texts)):
    for j in range(i+1, len(texts)):
        sim = sum(a*b for a,b in zip(embs[i], embs[j]))
        print(f"  '{texts[i]}' vs '{texts[j]}': cosine={sim:.6f}, equal={sim > 0.9999}")

# 检查 tokenizer
print("\n=== Tokenizer 测试 ===")
tok = model.tokenizer
for t in texts[:4]:
    ids = tok.encode(t)
    print(f"  '{t}': token_ids={ids}")

# 测试 pipeline
print("\n=== 直接用 model.forward ===")
import torch
for text in ["雪", "酒", "hello world"]:
    inputs = tok(text, return_tensors="pt")
    with torch.no_grad():
        outputs = model._first_module()(**inputs)
    if isinstance(outputs, dict):
        hidden = outputs.get("token_embeddings", outputs.get("last_hidden_state"))
        if hidden is not None:
            pooled = hidden.mean(dim=1)[0][:5]
            print(f"  '{text}': hidden_mean[:5]={pooled.tolist()}")
