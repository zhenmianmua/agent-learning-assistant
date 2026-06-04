import chromadb
from chromadb.utils import embedding_functions
import os
import random

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# paraphrase-multilingual-MiniLM-L12-v2：支持中文等多语言的嵌入模型
# 相比 all-MiniLM-L6-v2（仅英文），能正确编码中文字符
_MODEL_PATH = os.path.join(_PROJECT_ROOT, "sentence-transformersparaphrase-multilingual-MiniLM-L12-v2")
_DEFAULT_KB_DIR = os.path.join(_PROJECT_ROOT, "kb_data")


def _weighted_sample_without_replacement(items: list, weights: list, k: int, rng: random.Random) -> list:
    """加权无放回采样 k 个元素，权重越高被选中概率越大"""
    items = list(items)
    weights = list(weights)
    selected = []
    for _ in range(min(k, len(items))):
        total = sum(weights)
        if total <= 0:
            idx = rng.randint(0, len(items) - 1)
        else:
            r = rng.random() * total
            cum = 0
            idx = 0
            for i, w in enumerate(weights):
                cum += w
                if cum >= r:
                    idx = i
                    break
        selected.append(items.pop(idx))
        weights.pop(idx)
    return selected


class KnowledgeBase:
    """基于 ChromaDB 的本地知识库"""

    def __init__(self, persist_dir: str = _DEFAULT_KB_DIR):
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=_MODEL_PATH
        )
        self.collection = self.client.get_or_create_collection(
            name="learning_materials",
            embedding_function=self.ef,
        )

    def add_document(self, title: str, content: str, source: str = "") -> str:
        """添加文档到知识库"""
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
        if not paragraphs:
            return "错误：文档内容为空，未保存。"
        for i, para in enumerate(paragraphs):
            self.collection.add(
                documents=[para],
                metadatas=[{"title": title, "source": source, "chunk": i}],
                ids=[f"{title}_{i}"],
            )
        return f"已保存 {len(paragraphs)} 个段落到知识库，标题：{title}"

    def search(self, query: str, k: int = 10, source: str = "", where: dict = None,
               include_full_doc: bool = False,
               shuffle: bool = False, shuffle_pool: int = 40, seed: int = None) -> str:
        """搜索知识库，返回最相关的片段

        Args:
            source: 按 source 字段过滤（便捷参数，等价于 where={"source": source}）
            where: ChromaDB 元数据过滤条件，详见 ChromaDB where 文档
            include_full_doc: 为 True 时，匹配句后会附加该诗全文（按 chunk 排序拼接），便于深入分析
            shuffle: 为 True 时从更大的候选池中加权随机采样，避免同一关键词多次搜索总返回相同结果
            shuffle_pool: 候选池大小，默认 15。仅 shuffle=True 时生效
            seed: 随机种子，传入固定值可复现结果。None 则每次不同
        """
        if where is None and source:
            where = {"source": source}

        fetch_k = max(k, shuffle_pool) if shuffle else k
        results = self.collection.query(query_texts=[query], n_results=fetch_k, where=where)
        if not results["documents"][0]:
            return "知识库中未找到相关内容。"

        docs = results["documents"][0]
        metas = results["metadatas"][0]

        if shuffle and len(docs) > k:
            distances = results.get("distances", [[]])[0]
            rng = random.Random(seed)
            # 距离越小越相关，转为权重（epsilon 防除零）
            if distances and len(distances) == len(docs):
                weights = [1.0 / (d + 1e-6) for d in distances]
            else:
                weights = [1.0] * len(docs)
            # 加权无放回采样 k 个
            selected = _weighted_sample_without_replacement(
                list(range(len(docs))), weights, k, rng
            )
            selected.sort()
            docs = [docs[i] for i in selected]
            metas = [metas[i] for i in selected]

        output = []
        seen_titles = set()
        for doc, meta in zip(docs, metas):
            output.append(f"[{meta['title']}]: {doc}")
            seen_titles.add(meta['title'])

        if include_full_doc:
            for title in seen_titles:
                full = self._get_full_document(title)
                if full:
                    output.append(f"\n[{title}] 全文:\n{full}")

        return "\n".join(output)

    def _get_full_document(self, title: str) -> str:
        """获取指定标题的所有 chunk，按索引拼接为完整文档

        同 chunk 索引存在多条时保留最短的（防止旧整诗条目与新单句条目共存时重复拼接）"""
        data = self.collection.get(where={"title": title})
        if not data["documents"]:
            return ""
        chunks = sorted(
            zip(data["documents"], data["metadatas"]),
            key=lambda x: x[1].get("chunk", 0),
        )
        deduped = {}
        for doc, meta in chunks:
            idx = meta.get("chunk", 0)
            if idx not in deduped or len(doc) < len(deduped[idx]):
                deduped[idx] = doc
        return "\n".join(deduped[i] for i in sorted(deduped))
