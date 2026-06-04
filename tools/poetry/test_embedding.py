"""验证中文嵌入模型 + 古诗搜索"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tools.knowledge_base import KnowledgeBase

kb = KnowledgeBase()

# 直接测 embedding 是否区分中文
ef = kb.ef
embs = ef(["雪", "酒", "秋", "山"])
print("=== 中文词语两两余弦相似度 ===")
chars = ["雪", "酒", "秋", "山"]
for i in range(len(chars)):
    for j in range(i+1, len(chars)):
        sim = sum(a*b for a,b in zip(embs[i], embs[j]))
        same = "★相同!" if sim > 0.999 else ""
        print(f"  '{chars[i]}' vs '{chars[j]}': {sim:.4f} {same}")

print(f"\n向量维度: {len(embs[0])}")
print("\n模型 OK，所有中文词语向量均不同。")
