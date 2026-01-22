"""Article summarization with discussion prompts using Claude API"""

from typing import Dict, List
import anthropic
import logging
import json

from aggregator import Article
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ArticleSummarizer:
    """Generates summaries and discussion prompts using Claude API"""

    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key)

    def summarize_articles(
        self, articles_with_metadata: List[tuple]
    ) -> List[Dict]:
        """
        Generate summaries and discussion prompts for articles.
        Returns list of dicts with:
        - article: Article object
        - summary: 2-3 sentence summary
        - discussion_prompt: one thoughtful discussion question
        - theme: categorized theme
        - metadata: scores from filtering
        """
        summarized = []

        for article, metadata in articles_with_metadata:
            try:
                summary_data = self._summarize_single(article)
                summary_data["article"] = article
                summary_data["metadata"] = metadata
                summarized.append(summary_data)
            except Exception as e:
                logger.error(f"Error summarizing article '{article.title}': {e}")

        return summarized

    def _summarize_single(self, article: Article) -> Dict:
        """Generate summary and discussion prompt for a single article"""
        # Use content if available, otherwise use summary
        content = article.content if article.content else article.summary

        prompt = f"""You are creating a digest entry for an intellectually serious newsletter about masculinity and male psychology.

Article Details:
Title: {article.title}
Source: {article.source}
Author: {article.author if article.author else 'Unknown'}
Published: {article.published.strftime('%Y-%m-%d')}
Content: {content[:2000]}...

Please provide:

1. SUMMARY: A 2-3 sentence summary that captures the core argument or insight. Write in an engaging but scholarly tone, as if introducing the piece to an educated reader.

2. DISCUSSION_PROMPT: One thoughtful question that helps readers engage with the ideas conversationally. The question should:
   - Invite personal reflection or dialogue
   - Connect to broader themes or real-world experience
   - Avoid simple yes/no answers
   - Be specific to this article's ideas

3. THEME: Categorize into ONE of these themes:
   {', '.join(Config.THEMES)}

Respond with a JSON object:
{{
  "summary": "2-3 sentence summary here",
  "discussion_prompt": "Thoughtful question here?",
  "theme": "selected_theme"
}}"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                temperature=0.5,
                messages=[{"role": "user", "content": prompt}],
            )

            response_text = response.content[0].text

            # Parse JSON response
            result = self._extract_json_from_response(response_text)

            return {
                "summary": result.get("summary", "Summary unavailable"),
                "discussion_prompt": result.get(
                    "discussion_prompt", "What are your thoughts on this piece?"
                ),
                "theme": result.get("theme", "culture"),
            }

        except Exception as e:
            logger.error(f"Error calling Claude API: {e}")
            return {
                "summary": article.summary[:300] if article.summary else "No summary available",
                "discussion_prompt": "What are your thoughts on this article?",
                "theme": "culture",
            }

    def _extract_json_from_response(self, response_text: str) -> Dict:
        """Extract JSON object from Claude's response"""
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to find JSON within the response
            import re

            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                try:
                    return json.loads(json_match.group(0))
                except json.JSONDecodeError:
                    pass

        logger.error("Could not parse JSON from Claude response")
        return {}


def main():
    """Test the summarizer"""
    from config import Config
    from aggregator import FeedAggregator
    from filter import ArticleFilter

    if not Config.validate():
        return

    # Fetch and filter articles
    aggregator = FeedAggregator(Config.RSS_FEEDS, Config.DAYS_LOOKBACK)
    articles = aggregator.fetch_all_feeds()

    if not articles:
        print("No articles fetched")
        return

    article_filter = ArticleFilter(Config.ANTHROPIC_API_KEY)
    top_articles = article_filter.filter_and_rank(articles, Config.MAX_ARTICLES)

    # Summarize
    summarizer = ArticleSummarizer(Config.ANTHROPIC_API_KEY)
    summarized = summarizer.summarize_articles(top_articles)

    print(f"\n{'='*80}")
    print(f"SUMMARIZED DIGEST ENTRIES")
    print(f"{'='*80}\n")

    for i, entry in enumerate(summarized, 1):
        article = entry["article"]
        print(f"{i}. {article.title}")
        print(f"   Source: {article.source} | Theme: {entry['theme'].upper()}")
        print(f"\n   Summary: {entry['summary']}")
        print(f"\n   Discussion: {entry['discussion_prompt']}")
        print(f"\n   URL: {article.url}")
        print(f"\n   {'-'*76}\n")


if __name__ == "__main__":
    main()
