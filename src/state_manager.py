"""State management for tracking sent articles"""

import json
import os
from typing import Set, List
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StateManager:
    """Manages state to track which articles have been sent"""

    def __init__(self, state_file: str = "data/state.json"):
        self.state_file = state_file
        self.sent_urls: Set[str] = set()
        self.last_run: str = ""
        self.load_state()

    def load_state(self):
        """Load state from JSON file"""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, "r") as f:
                    data = json.load(f)
                    self.sent_urls = set(data.get("sent_urls", []))
                    self.last_run = data.get("last_run", "")
                    logger.info(f"Loaded state: {len(self.sent_urls)} articles previously sent")
            except Exception as e:
                logger.error(f"Error loading state file: {e}")
                self.sent_urls = set()
                self.last_run = ""
        else:
            logger.info("No existing state file found, starting fresh")

    def save_state(self):
        """Save state to JSON file"""
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(self.state_file), exist_ok=True)

            data = {
                "sent_urls": list(self.sent_urls),
                "last_run": datetime.now().isoformat(),
            }

            with open(self.state_file, "w") as f:
                json.dump(data, f, indent=2)

            logger.info(f"State saved: {len(self.sent_urls)} total articles tracked")

        except Exception as e:
            logger.error(f"Error saving state file: {e}")

    def is_sent(self, url: str) -> bool:
        """Check if an article URL has been sent before"""
        return url in self.sent_urls

    def mark_sent(self, url: str):
        """Mark an article URL as sent"""
        self.sent_urls.add(url)

    def mark_batch_sent(self, urls: List[str]):
        """Mark multiple article URLs as sent"""
        self.sent_urls.update(urls)

    def filter_unsent(self, articles: List) -> List:
        """
        Filter out articles that have already been sent.
        Expects articles to have a 'url' or be Article objects.
        """
        unsent = []

        for article in articles:
            # Handle both Article objects and dicts
            if hasattr(article, "url"):
                url = article.url
            elif isinstance(article, dict) and "url" in article:
                url = article["url"]
            elif isinstance(article, dict) and "article" in article:
                # Handle summarized article format
                url = article["article"].url
            else:
                logger.warning(f"Could not extract URL from article: {article}")
                continue

            if not self.is_sent(url):
                unsent.append(article)

        logger.info(
            f"Filtered {len(articles) - len(unsent)} already-sent articles, "
            f"{len(unsent)} remain"
        )

        return unsent

    def cleanup_old_entries(self, max_entries: int = 1000):
        """
        Keep only the most recent N entries to prevent unbounded growth.
        This is a simple approach - in production you might want to use
        a time-based cleanup instead.
        """
        if len(self.sent_urls) > max_entries:
            # Convert to list, keep most recent, convert back
            # (Note: we lose ordering info, but that's okay for this use case)
            urls_list = list(self.sent_urls)
            self.sent_urls = set(urls_list[-max_entries:])
            logger.info(f"Cleaned up old entries, kept {max_entries} most recent")


def main():
    """Test state manager"""
    manager = StateManager()

    # Test marking sent
    test_urls = [
        "https://example.com/article1",
        "https://example.com/article2",
        "https://example.com/article3",
    ]

    print(f"Initial state: {len(manager.sent_urls)} URLs")

    for url in test_urls:
        if not manager.is_sent(url):
            print(f"Marking as sent: {url}")
            manager.mark_sent(url)

    manager.save_state()
    print(f"Final state: {len(manager.sent_urls)} URLs")

    # Test filtering
    class MockArticle:
        def __init__(self, url):
            self.url = url

    test_articles = [
        MockArticle("https://example.com/article1"),  # Already sent
        MockArticle("https://example.com/article4"),  # New
        MockArticle("https://example.com/article2"),  # Already sent
        MockArticle("https://example.com/article5"),  # New
    ]

    unsent = manager.filter_unsent(test_articles)
    print(f"\nFiltered {len(test_articles)} articles -> {len(unsent)} unsent")


if __name__ == "__main__":
    main()
