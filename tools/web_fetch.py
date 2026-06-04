import json
import random
import time

import requests
from bs4 import BeautifulSoup

_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
]


def _get_headers():
    return {"User-Agent": random.choice(_USER_AGENTS)}


def fetch_webpage(url: str, max_chars: int = 3000) -> str:
    """抓取并解析网页正文。

    Args:
        url: 网页URL
        max_chars: 最大返回字符数（防止token爆炸）

    Returns:
        网页正文文本（截断到max_chars）
    """
    try:
        time.sleep(random.uniform(1, 3))

        resp = requests.get(url, headers=_get_headers(), timeout=10)
        resp.encoding = resp.apparent_encoding

        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True)
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        text = "\n".join(lines)

        if len(text) > max_chars:
            text = text[:max_chars] + "...(内容已截断)"
        return text
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)
