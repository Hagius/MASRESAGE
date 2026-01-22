#!/usr/bin/env python3
"""
MASRESAGE - Weekly Masculinity Digest Agent

Main orchestration script that:
1. Aggregates articles from RSS feeds
2. Filters and ranks using Claude API
3. Generates summaries and discussion prompts
4. Sends email digest via Resend
5. Tracks sent articles to avoid duplicates
"""

import sys
import logging
from datetime import datetime
from typing import List, Dict

from config import Config
from aggregator import FeedAggregator, Article
from filter import ArticleFilter
from summarizer import ArticleSummarizer
from email_sender import EmailSender
from state_manager import StateManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class DigestOrchestrator:
    """Orchestrates the entire digest generation and delivery process"""

    def __init__(self):
        self.aggregator = FeedAggregator(Config.RSS_FEEDS, Config.DAYS_LOOKBACK)
        self.filter = ArticleFilter(Config.ANTHROPIC_API_KEY)
        self.summarizer = ArticleSummarizer(Config.ANTHROPIC_API_KEY)
        self.email_sender = EmailSender(Config.RESEND_API_KEY, Config.FROM_EMAIL)
        self.state_manager = StateManager()

    def run(self, dry_run: bool = False) -> bool:
        """
        Run the complete digest generation pipeline.

        Args:
            dry_run: If True, don't send email or update state

        Returns:
            True if successful, False otherwise
        """
        logger.info("=" * 80)
        logger.info("Starting Weekly Masculinity Digest generation")
        logger.info("=" * 80)

        # Step 1: Aggregate articles
        logger.info("\n[1/6] Aggregating articles from RSS feeds...")
        all_articles = self.aggregator.fetch_all_feeds()

        if not all_articles:
            logger.warning("No articles found from any source")
            return self._handle_empty_week(dry_run)

        # Step 2: Filter out already-sent articles
        logger.info("\n[2/6] Filtering out previously sent articles...")
        unsent_articles = self.state_manager.filter_unsent(all_articles)

        if not unsent_articles:
            logger.warning("All fetched articles have already been sent")
            return self._handle_empty_week(dry_run)

        # Step 3: Filter and rank by relevance and rigor
        logger.info("\n[3/6] Filtering and ranking articles with Claude...")
        top_articles = self.filter.filter_and_rank(
            unsent_articles, max_articles=Config.MAX_ARTICLES
        )

        if len(top_articles) < Config.MIN_ARTICLES:
            logger.warning(
                f"Only {len(top_articles)} quality articles found "
                f"(minimum: {Config.MIN_ARTICLES})"
            )
            return self._handle_low_content_week(top_articles, dry_run)

        # Step 4: Generate summaries and discussion prompts
        logger.info("\n[4/6] Generating summaries and discussion prompts...")
        digest_entries = self.summarizer.summarize_articles(top_articles)

        if not digest_entries:
            logger.error("Failed to generate summaries")
            return False

        # Step 5: Send email
        logger.info("\n[5/6] Preparing and sending email digest...")
        self._print_digest_preview(digest_entries)

        if dry_run:
            logger.info("\n[DRY RUN] Email not sent, state not updated")
            return True

        week_of = datetime.now().strftime("%B %d, %Y")
        email_sent = self.email_sender.send_digest(
            Config.TO_EMAIL, digest_entries, week_of
        )

        if not email_sent:
            logger.error("Failed to send email digest")
            return False

        # Step 6: Update state
        logger.info("\n[6/6] Updating state to mark articles as sent...")
        sent_urls = [entry["article"].url for entry in digest_entries]
        self.state_manager.mark_batch_sent(sent_urls)
        self.state_manager.save_state()

        logger.info("\n" + "=" * 80)
        logger.info("✓ Digest generation and delivery completed successfully!")
        logger.info("=" * 80)

        return True

    def _handle_empty_week(self, dry_run: bool) -> bool:
        """Handle weeks with no new content"""
        logger.info("\nNo new content available for this week's digest")
        logger.info("Consider implementing 'from the archives' feature for this scenario")

        # For now, just skip sending
        if not dry_run:
            logger.info("Skipping email send for this week")

        return True

    def _handle_low_content_week(
        self, articles: List[tuple], dry_run: bool
    ) -> bool:
        """Handle weeks with fewer articles than desired"""
        logger.info(
            f"\nLow content week: {len(articles)} articles "
            f"(below minimum of {Config.MIN_ARTICLES})"
        )

        # Could implement fallback strategies here:
        # - Include older "from the archives" content
        # - Lower the quality threshold temporarily
        # - Skip the week entirely

        # For now, send what we have if it's at least 1 article
        if len(articles) >= 1:
            logger.info("Sending digest with available articles...")
            return True
        else:
            logger.info("Skipping digest for this week")
            return True

    def _print_digest_preview(self, digest_entries: List[Dict]):
        """Print a preview of the digest"""
        print("\n" + "=" * 80)
        print("DIGEST PREVIEW")
        print("=" * 80 + "\n")

        for i, entry in enumerate(digest_entries, 1):
            article = entry["article"]
            print(f"{i}. {article.title}")
            print(f"   [{entry['theme'].upper()}] {article.source}")
            print(f"   {article.url}")
            print(f"\n   {entry['summary']}")
            print(f"\n   💬 {entry['discussion_prompt']}")
            print("\n" + "-" * 80 + "\n")


def main():
    """Main entry point"""
    # Parse command line arguments
    dry_run = "--dry-run" in sys.argv

    if dry_run:
        logger.info("Running in DRY RUN mode - no email will be sent")

    # Validate configuration
    if not Config.validate():
        logger.error("Configuration validation failed")
        sys.exit(1)

    # Run orchestrator
    orchestrator = DigestOrchestrator()

    try:
        success = orchestrator.run(dry_run=dry_run)
        sys.exit(0 if success else 1)

    except KeyboardInterrupt:
        logger.info("\nOperation cancelled by user")
        sys.exit(130)

    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
