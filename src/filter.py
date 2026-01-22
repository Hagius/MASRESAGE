"""Article filtering and ranking using Claude API"""

from typing import List, Dict, Tuple
import anthropic
import logging
import json

from aggregator import Article

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ArticleFilter:
    """Filters and ranks articles using Claude API"""

    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key)

    def filter_and_rank(
        self, articles: List[Article], max_articles: int = 5
    ) -> List[Tuple[Article, Dict]]:
        """
        Filter articles for relevance and rank by intellectual rigor.
        Returns list of (article, metadata) tuples where metadata includes:
        - relevance_score: 0-10
        - rigor_score: 0-10
        - reasoning: explanation of scores
        """
        if not articles:
            logger.warning("No articles to filter")
            return []

        logger.info(f"Filtering and ranking {len(articles)} articles...")

        # Process articles in batches to avoid context length issues
        batch_size = 10
        scored_articles = []

        for i in range(0, len(articles), batch_size):
            batch = articles[i : i + batch_size]
            batch_scores = self._score_batch(batch)
            scored_articles.extend(batch_scores)

        # Filter out articles with low relevance (< 6/10)
        relevant_articles = [
            (article, metadata)
            for article, metadata in scored_articles
            if metadata["relevance_score"] >= 6
        ]

        logger.info(
            f"Filtered to {len(relevant_articles)} relevant articles "
            f"(from {len(articles)} total)"
        )

        # Sort by combined score (relevance + rigor)
        relevant_articles.sort(
            key=lambda x: x[1]["relevance_score"] + x[1]["rigor_score"], reverse=True
        )

        # Return top N articles
        top_articles = relevant_articles[:max_articles]

        logger.info(f"Selected top {len(top_articles)} articles for digest")

        return top_articles

    def _score_batch(self, articles: List[Article]) -> List[Tuple[Article, Dict]]:
        """Score a batch of articles"""
        # Prepare articles for evaluation
        articles_text = self._format_articles_for_prompt(articles)

        prompt = f"""You are an expert curator for a digest focused on masculinity, male psychology, and gender research. Your role is to evaluate articles for:

1. RELEVANCE (0-10): How closely does the article relate to:
   - Masculinity and male identity
   - Male psychology and mental health
   - Fatherhood and family dynamics
   - Boys' and men's education
   - Gender research and policy affecting men

2. INTELLECTUAL RIGOR (0-10): Assess the quality of thinking:
   - Uses academic citations or data
   - Written by credentialed experts
   - Presents nuanced, evidence-based arguments
   - Avoids purely ideological or partisan framing
   - Engages with complexity rather than simplistic narratives

For each article, provide scores and brief reasoning.

Articles to evaluate:

{articles_text}

Respond with a JSON array of objects, each containing:
- "index": article index (0-based)
- "relevance_score": 0-10
- "rigor_score": 0-10
- "reasoning": 2-3 sentence explanation

Example format:
[
  {{
    "index": 0,
    "relevance_score": 8,
    "rigor_score": 7,
    "reasoning": "Directly addresses boys' educational outcomes with cited research. Author is credentialed scholar. Could be more rigorous in methodology discussion."
  }},
  ...
]"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4000,
                temperature=0.3,
                messages=[{"role": "user", "content": prompt}],
            )

            # Parse response
            response_text = response.content[0].text

            # Extract JSON from response
            scores = self._extract_json_from_response(response_text)

            # Match scores back to articles
            scored_articles = []
            for score_data in scores:
                idx = score_data["index"]
                if 0 <= idx < len(articles):
                    metadata = {
                        "relevance_score": score_data["relevance_score"],
                        "rigor_score": score_data["rigor_score"],
                        "reasoning": score_data["reasoning"],
                    }
                    scored_articles.append((articles[idx], metadata))

            return scored_articles

        except Exception as e:
            logger.error(f"Error scoring articles: {e}")
            # Return articles with default low scores if scoring fails
            return [(article, {"relevance_score": 5, "rigor_score": 5, "reasoning": "Scoring failed"}) for article in articles]

    def _format_articles_for_prompt(self, articles: List[Article]) -> str:
        """Format articles for the Claude prompt"""
        formatted = []

        for i, article in enumerate(articles):
            # Truncate content to avoid excessive context length
            content_preview = article.content[:500] if article.content else article.summary[:500]

            formatted.append(f"""[Article {i}]
Title: {article.title}
Source: {article.source}
Author: {article.author if article.author else 'Unknown'}
Published: {article.published.strftime('%Y-%m-%d')}
Content: {content_preview}...
URL: {article.url}
""")

        return "\n".join(formatted)

    def _extract_json_from_response(self, response_text: str) -> List[Dict]:
        """Extract JSON array from Claude's response"""
        try:
            # Try to parse the entire response as JSON first
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to find JSON within the response
            import re

            json_match = re.search(r'\[[\s\S]*\]', response_text)
            if json_match:
                try:
                    return json.loads(json_match.group(0))
                except json.JSONDecodeError:
                    pass

        logger.error("Could not parse JSON from Claude response")
        logger.debug(f"Response was: {response_text}")
        return []


def main():
    """Test the filter"""
    from config import Config
    from aggregator import FeedAggregator

    if not Config.validate():
        return

    # Fetch articles
    aggregator = FeedAggregator(Config.RSS_FEEDS, Config.DAYS_LOOKBACK)
    articles = aggregator.fetch_all_feeds()

    if not articles:
        print("No articles fetched")
        return

    # Filter and rank
    article_filter = ArticleFilter(Config.ANTHROPIC_API_KEY)
    top_articles = article_filter.filter_and_rank(articles, Config.MAX_ARTICLES)

    print(f"\n{'='*80}")
    print(f"TOP {len(top_articles)} ARTICLES FOR THIS WEEK'S DIGEST")
    print(f"{'='*80}\n")

    for i, (article, metadata) in enumerate(top_articles, 1):
        print(f"{i}. {article.title}")
        print(f"   Source: {article.source} | Author: {article.author}")
        print(f"   Scores: Relevance={metadata['relevance_score']}/10, "
              f"Rigor={metadata['rigor_score']}/10")
        print(f"   Reasoning: {metadata['reasoning']}")
        print(f"   URL: {article.url}")
        print()


if __name__ == "__main__":
    main()
