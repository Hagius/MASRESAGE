"""RSS Feed Aggregation Module"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional
import feedparser
import requests
from bs4 import BeautifulSoup
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Article:
    """Represents a single article from an RSS feed"""

    def __init__(
        self,
        title: str,
        url: str,
        source: str,
        published: datetime,
        summary: str = "",
        author: str = "",
        content: str = "",
    ):
        self.title = title
        self.url = url
        self.source = source
        self.published = published
        self.summary = summary
        self.author = author
        self.content = content

    def to_dict(self) -> Dict:
        """Convert article to dictionary"""
        return {
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "published": self.published.isoformat(),
            "summary": self.summary,
            "author": self.author,
            "content": self.content,
        }

    def __repr__(self) -> str:
        return f"Article(title='{self.title}', source='{self.source}', published={self.published})"


class FeedAggregator:
    """Aggregates articles from multiple RSS feeds"""

    def __init__(self, feeds: List[Dict[str, str]], days_lookback: int = 7):
        self.feeds = feeds
        self.days_lookback = days_lookback
        self.cutoff_date = datetime.now() - timedelta(days=days_lookback)

    def fetch_all_feeds(self) -> List[Article]:
        """Fetch articles from all configured RSS feeds"""
        all_articles = []

        for feed_config in self.feeds:
            try:
                articles = self._fetch_feed(feed_config)
                all_articles.extend(articles)
                logger.info(f"Fetched {len(articles)} articles from {feed_config['name']}")
            except Exception as e:
                logger.error(f"Error fetching feed {feed_config['name']}: {e}")

        # Sort by publication date (newest first)
        all_articles.sort(key=lambda x: x.published, reverse=True)

        logger.info(f"Total articles fetched: {len(all_articles)}")
        return all_articles

    def _fetch_feed(self, feed_config: Dict[str, str]) -> List[Article]:
        """Fetch articles from a single RSS feed"""
        feed_url = feed_config["url"]
        feed_name = feed_config["name"]
        filter_keywords = feed_config.get("filter_keywords", [])

        # Parse the RSS feed
        feed = feedparser.parse(feed_url)

        if feed.bozo:
            logger.warning(f"Feed {feed_name} has parsing errors: {feed.bozo_exception}")

        articles = []

        for entry in feed.entries:
            # Parse publication date
            published = self._parse_date(entry)

            # Skip articles older than cutoff date
            if published < self.cutoff_date:
                continue

            # Extract article details
            title = entry.get("title", "")
            url = entry.get("link", "")
            summary = entry.get("summary", entry.get("description", ""))
            author = entry.get("author", entry.get("dc:creator", ""))

            # Get full content if available
            content = ""
            if hasattr(entry, "content"):
                content = entry.content[0].value if entry.content else ""
            elif summary:
                content = summary

            # Clean HTML from content
            content = self._clean_html(content)
            summary = self._clean_html(summary)

            # Apply keyword filtering (if keywords are specified)
            if filter_keywords:
                text_to_check = f"{title} {summary} {content}".lower()
                if not any(keyword.lower() in text_to_check for keyword in filter_keywords):
                    continue

            article = Article(
                title=title,
                url=url,
                source=feed_name,
                published=published,
                summary=summary,
                author=author,
                content=content,
            )

            articles.append(article)

        return articles

    def _parse_date(self, entry) -> datetime:
        """Parse publication date from feed entry"""
        # Try different date fields
        date_fields = [
            "published_parsed",
            "updated_parsed",
            "created_parsed",
        ]

        for field in date_fields:
            if hasattr(entry, field):
                time_struct = getattr(entry, field)
                if time_struct:
                    try:
                        return datetime(*time_struct[:6])
                    except (TypeError, ValueError):
                        pass

        # If no date found, use current time
        logger.warning(f"No publication date found for entry: {entry.get('title', 'Unknown')}")
        return datetime.now()

    def _clean_html(self, html_text: str) -> str:
        """Remove HTML tags and clean up text"""
        if not html_text:
            return ""

        soup = BeautifulSoup(html_text, "lxml")
        text = soup.get_text(separator=" ", strip=True)

        # Remove excessive whitespace
        text = " ".join(text.split())

        return text

    def get_article_content(self, article: Article) -> Optional[str]:
        """
        Attempt to fetch full article content from URL
        (This is a best-effort approach and may not work for all sites)
        """
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(article.url, headers=headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, "lxml")

            # Try to find main content (this is site-dependent)
            # Common selectors for article content
            selectors = [
                "article",
                ".post-content",
                ".entry-content",
                ".article-content",
                "main",
            ]

            for selector in selectors:
                content = soup.select_one(selector)
                if content:
                    text = content.get_text(separator=" ", strip=True)
                    return " ".join(text.split())

            # Fallback: return what we have
            return article.content

        except Exception as e:
            logger.warning(f"Could not fetch full content for {article.url}: {e}")
            return article.content


def main():
    """Test the aggregator"""
    from config import Config

    aggregator = FeedAggregator(Config.RSS_FEEDS, Config.DAYS_LOOKBACK)
    articles = aggregator.fetch_all_feeds()

    print(f"\n{'='*80}")
    print(f"Fetched {len(articles)} articles from the last {Config.DAYS_LOOKBACK} days")
    print(f"{'='*80}\n")

    for i, article in enumerate(articles[:10], 1):
        print(f"{i}. {article.title}")
        print(f"   Source: {article.source}")
        print(f"   Published: {article.published.strftime('%Y-%m-%d %H:%M')}")
        print(f"   URL: {article.url}")
        print(f"   Summary: {article.summary[:150]}...")
        print()


if __name__ == "__main__":
    main()
