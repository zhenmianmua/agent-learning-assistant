import json
import requests
from bs4 import BeautifulSoup

def fetch_webpage(url: str, max_chars: int = 3000) -> str:
    """
    抓取并解析网页正文，一个标准的小爬虫

    Args:
        url: 网页URL
        max_chars: 最大返回字符数（防止token爆炸）

    Returns:
        网页正文文本（截断到max_chars）
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        } # 构造请求头
        resp = requests.get(url, headers=headers, timeout=10)
        # 发送请求，并设置截断时间
        resp.encoding = resp.apparent_encoding
        # 检测编码，防止混乱

        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        # 移除标签，依次为JS代码、CSS样式、导航栏、页脚、页头
        # 留下的可以看作正文
        
        text = soup.get_text(separator="\n", strip=True)
        # 压缩多余空行
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        text = "\n".join(lines)

        if len(text) > max_chars:
            text = text[:max_chars] + "...(内容已截断)"
        return text
    except Exception as e:
        return json.dumps({"error": str(e)})