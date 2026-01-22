"""Configuration management for MASRESAGE"""

import os
from typing import List, Dict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Central configuration for the digest agent"""

    # API Keys
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    RESEND_API_KEY = os.getenv("RESEND_API_KEY")

    # Email Configuration
    FROM_EMAIL = os.getenv("FROM_EMAIL", "digest@masresage.com")
    TO_EMAIL = os.getenv("TO_EMAIL")

    # Content Settings
    MIN_ARTICLES = int(os.getenv("MIN_ARTICLES", "3"))
    MAX_ARTICLES = int(os.getenv("MAX_ARTICLES", "5"))
    DAYS_LOOKBACK = int(os.getenv("DAYS_LOOKBACK", "7"))

    # RSS Feed Sources
    RSS_FEEDS: List[Dict[str, str]] = [
        # Think tanks and research institutions
        {
            "name": "AEI",
            "url": "https://www.aei.org/feed/",
            "filter_keywords": ["masculinity", "reeves", "boys", "men", "gender", "male"],
        },
        {
            "name": "Institute for Family Studies",
            "url": "https://ifstudies.org/feed",
            "filter_keywords": ["masculinity", "father", "boys", "men", "male"],
        },
        {
            "name": "Brookings Institution",
            "url": "https://www.brookings.edu/feed/",
            "filter_keywords": ["gender policy", "masculinity", "boys", "men"],
        },

        # Substack writers
        {
            "name": "Rob Henderson",
            "url": "https://robkhenderson.substack.com/feed",
            "filter_keywords": [],  # Include all articles from this source
        },
        {
            "name": "Scott Barry Kaufman",
            "url": "https://scottbarrykaufman.substack.com/feed",
            "filter_keywords": ["masculinity", "male", "men", "gender"],
        },

        # Google Scholar RSS feeds (these need to be set up manually via Google Scholar alerts)
        # Users should create their own alerts and add the RSS URLs here
        # Example structure:
        # {
        #     "name": "Google Scholar: Masculinity Psychology",
        #     "url": "https://scholar.google.com/scholar_alerts?view_op=view_alert&hl=en&alert_id=...",
        #     "filter_keywords": [],
        # },
    ]

    # Themes for categorization
    THEMES = [
        "philosophy",
        "psychology",
        "policy",
        "culture",
        "education",
        "fatherhood",
        "relationships",
    ]

    @classmethod
    def validate(cls) -> bool:
        """Validate that required configuration is present"""
        required = [
            ("ANTHROPIC_API_KEY", cls.ANTHROPIC_API_KEY),
            ("RESEND_API_KEY", cls.RESEND_API_KEY),
            ("TO_EMAIL", cls.TO_EMAIL),
        ]

        missing = [name for name, value in required if not value]

        if missing:
            print(f"Missing required configuration: {', '.join(missing)}")
            print("Please check your .env file")
            return False

        return True
