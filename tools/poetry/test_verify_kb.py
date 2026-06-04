"""验证诗集是否正确导入知识库"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tools.knowledge_base import KnowledgeBase


def verify():
    kb = KnowledgeBase()
    coll = kb.collection

    # 只筛选古诗相关条目
    all_data = coll.get()
    poetry_entries = [
        (doc, meta) for doc, meta in zip(all_data["documents"], all_data["metadatas"])
        if meta.get("source", "").startswith("poetry_corpus:")
    ]

    # 1. 总量
    print(f"古诗条目总数: {len(poetry_entries)}")

    # 2. 按作者统计
    from collections import Counter
    author_counts = Counter()
    for _, meta in poetry_entries:
        author = meta["source"].replace("poetry_corpus:", "")
        author_counts[author] += 1
    print(f"\n按作者统计:")
    for author, count in author_counts.items():
        print(f"  {author}: {count} 句")

    # 3. 抽查诗题
    titles = list(dict.fromkeys(m["title"] for _, m in poetry_entries))
    print(f"\n诗题数: {len(titles)}")
    print("前10首:")
    for t in titles[:10]:
        print(f"  {t}")

    # 4. 语义搜索（限定古诗范围 + 附带全文）
    print(f"\n语义搜索: '月' (include_full_doc=True)")
    result = kb.search("月", k=3, where={
        "$or": [
            {"source": "poetry_corpus:陆游"},
            {"source": "poetry_corpus:元好问"},
            {"source": "poetry_corpus:李白"},
        ]
    }, include_full_doc=True, shuffle = True)
    print(result)


if __name__ == "__main__":
    verify()
