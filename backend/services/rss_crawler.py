import feedparser
import httpx
import logging
from datetime import datetime, timezone
from typing import List, Dict, Optional
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def build_rss_url(rsshub_base_url: str, wechat_id: str) -> str:
    """根据公众号标识构建 RSSHub 订阅地址（搜狗来源）"""
    base = rsshub_base_url.rstrip("/")
    wechat_id = wechat_id.strip()
    return f"{base}/wechat/sogou/{wechat_id}"


async def fetch_rss_feed(rss_url: str, timeout: int = 30) -> List[Dict]:
    """抓取并解析 RSS Feed，返回文章列表"""
    articles = []
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(rss_url)
            response.raise_for_status()
            feed_content = response.text

        feed = feedparser.parse(feed_content)
        if feed.bozo and not feed.entries:
            logger.warning(f"RSS解析警告: {rss_url}, bozo_exception={getattr(feed, 'bozo_exception', None)}")

        for entry in feed.entries:
            published_at = None
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                published_at = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)

            summary = entry.get("summary", "") or ""
            content_raw = ""
            if hasattr(entry, "content") and entry.content:
                content_raw = entry.content[0].get("value", "")

            clean_summary = _strip_html(summary)[:500]
            clean_content = _strip_html(content_raw or summary)[:3000]

            articles.append({
                "title": entry.get("title", "无标题").strip(),
                "url": entry.get("link", ""),
                "summary": clean_summary,
                "content": clean_content,
                "published_at": published_at,
            })

    except httpx.HTTPError as e:
        logger.error(f"抓取RSS失败 {rss_url}: {e}")
    except Exception as e:
        logger.error(f"解析RSS异常 {rss_url}: {e}", exc_info=True)

    return articles


def _strip_html(html: str) -> str:
    """去除HTML标签，保留纯文本"""
    if not html:
        return ""
    try:
        soup = BeautifulSoup(html, "lxml")
        return soup.get_text(separator=" ", strip=True)
    except Exception:
        return html
