import json
from ddgs import DDGS
# from duckduckgo_search import DDGS

def web_search(query: str, max_results: int = 5) -> str:
    """
    使用 DuckDuckGo 搜索网页（免费，无需API Key）

    Args:
        query: 搜索关键词
        max_results: 返回结果数量

    Returns:
        JSON格式的搜索结果列表
    """
    try:
        with DDGS() as ddgs:
            results = []
            for r in ddgs.text(query, max_results=max_results):
                # 文本搜索方法，每个结果都是字典形式，包含的东西就是下面3个
                # 类似的，.images即为图片搜索，.news搜索新闻
                results.append({
                    "title": r["title"],
                    "href": r["href"],
                    "snippet": r["body"],
                })
            return json.dumps(results, ensure_ascii=False)
        # 将python对象转换成JSON格式的字符串，ensure_ascii=False可以保留非ascii码的字符（中文）
    except Exception as e:
        return json.dumps({"error": str(e)})
    