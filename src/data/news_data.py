"""
src/data/news_data.py
Fetches recent news headlines for tickers using NewsAPI and yfinance news.
"""

import logging
import requests
from datetime import datetime, timedelta
from typing import List, Optional
import yfinance as yf

logger = logging.getLogger(__name__)


class NewsDataClient:
    """Fetch and aggregate financial news for US stocks."""

    def __init__(self, news_api_key: str = ""):
        self.news_api_key = news_api_key
        self.base_url = "https://newsapi.org/v2/everything"

    def get_ticker_news(self, ticker: str, days_back: int = 2, max_articles: int = 10) -> List[dict]:
        """
        Get recent news for a ticker from multiple sources.
        Returns list of {title, source, published_at, url, description}.
        """
        articles = []

        # Source 1: yfinance news (always free)
        articles += self._get_yfinance_news(ticker, max_articles=max_articles)

        # Source 2: NewsAPI (if key provided)
        if self.news_api_key:
            articles += self._get_newsapi_articles(ticker, days_back=days_back, 
                                                   max_articles=max_articles)

        # Deduplicate by title
        seen = set()
        unique = []
        for a in articles:
            key = a["title"][:60]
            if key not in seen:
                seen.add(key)
                unique.append(a)

        return unique[:max_articles]

    def _get_yfinance_news(self, ticker: str, max_articles: int = 5) -> List[dict]:
        """Pull news from yfinance."""
        try:
            t = yf.Ticker(ticker)
            news = t.news or []
            result = []
            for item in news[:max_articles]:
                result.append({
                    "title": item.get("title", ""),
                    "source": item.get("publisher", "Yahoo Finance"),
                    "published_at": datetime.fromtimestamp(
                        item.get("providerPublishTime", 0)
                    ).isoformat(),
                    "url": item.get("link", ""),
                    "description": item.get("summary", ""),
                })
            return result
        except Exception as e:
            logger.debug(f"yfinance news error for {ticker}: {e}")
            return []

    def _get_newsapi_articles(self, ticker: str, days_back: int = 2,
                              max_articles: int = 5) -> List[dict]:
        """Pull articles from NewsAPI."""
        try:
            from_date = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")
            params = {
                "q": ticker,
                "from": from_date,
                "language": "en",
                "sortBy": "publishedAt",
                "pageSize": max_articles,
                "apiKey": self.news_api_key,
                "domains": "reuters.com,bloomberg.com,cnbc.com,marketwatch.com,"
                           "wsj.com,ft.com,seekingalpha.com,thestreet.com",
            }
            resp = requests.get(self.base_url, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            result = []
            for a in data.get("articles", []):
                result.append({
                    "title": a.get("title", ""),
                    "source": a.get("source", {}).get("name", ""),
                    "published_at": a.get("publishedAt", ""),
                    "url": a.get("url", ""),
                    "description": a.get("description", ""),
                })
            return result
        except Exception as e:
            logger.debug(f"NewsAPI error for {ticker}: {e}")
            return []

    def format_for_ai(self, articles: List[dict]) -> str:
        """Format news list into a clean text block for AI analysis."""
        if not articles:
            return "No recent news available."
        lines = []
        for i, a in enumerate(articles[:8], 1):
            pub = a.get("published_at", "")[:10]
            lines.append(f"{i}. [{pub}] {a['title']} — {a['source']}")
            if a.get("description"):
                lines.append(f"   {a['description'][:150]}...")
        return "\n".join(lines)
