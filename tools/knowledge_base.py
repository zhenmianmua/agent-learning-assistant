import chromadb
from chromadb.utils import embedding_functions
import os

_MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "all-MiniLM-L6-v2")
_MODEL_PATH = os.path.abspath(_MODEL_DIR)


class KnowledgeBase:
    """基于 ChromaDB 的本地知识库"""

    def __init__(self, persist_dir: str = "./kb_data"):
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

    def search(self, query: str, k: int = 3) -> str:
        """搜索知识库，返回最相关的片段"""
        results = self.collection.query(query_texts=[query], n_results=k)
        if not results["documents"][0]:
            return "知识库中未找到相关内容。"

        output = []
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            output.append(f"[{meta['title']}]: {doc}")
        return "\n\n".join(output)
