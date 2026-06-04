import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tools.knowledge_base import KnowledgeBase

kb = KnowledgeBase()
coll = kb.collection

print(f'Embedding function: {coll._embedding_function}')
print(f'Model path exists: {os.path.exists(kb.ef.model_name)}')
print(f'Model path: {kb.ef.model_name}')

# 直接测试 embedding function
ef = kb.ef
emb1 = ef(['雪'])[0]
emb2 = ef(['酒'])[0]
print(f'\n雪 embedding[:5]: {emb1[:5]}')
print(f'酒 embedding[:5]: {emb2[:5]}')
print(f'Vectors equal: {all(a == b for a, b in zip(emb1, emb2))}')
print(f'Vector length: {len(emb1)}')
