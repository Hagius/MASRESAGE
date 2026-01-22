"""Email delivery using Resend API"""

import os
from typing import List, Dict
import resend
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EmailSender:
    """Sends digest emails using Resend API"""

    def __init__(self, api_key: str, from_email: str):
        resend.api_key = api_key
        self.from_email = from_email

    def send_digest(
        self, to_email: str, digest_entries: List[Dict], week_of: str = None
    ) -> bool:
        """
        Send the weekly digest email.

        Args:
            to_email: Recipient email address
            digest_entries: List of dicts with article, summary, discussion_prompt, theme
            week_of: Date string for the week (e.g., "January 20, 2026")

        Returns:
            True if sent successfully, False otherwise
        """
        if not digest_entries:
            logger.warning("No digest entries to send")
            return False

        # Generate week_of if not provided
        if not week_of:
            week_of = datetime.now().strftime("%B %d, %Y")

        # Generate HTML content
        html_content = self._generate_html(digest_entries, week_of)

        # Generate plain text fallback
        text_content = self._generate_text(digest_entries, week_of)

        # Send email
        try:
            params = {
                "from": self.from_email,
                "to": [to_email],
                "subject": f"Weekly Masculinity Digest - {week_of}",
                "html": html_content,
                "text": text_content,
            }

            response = resend.Emails.send(params)

            logger.info(f"Digest sent successfully to {to_email}")
            logger.info(f"Email ID: {response.get('id', 'unknown')}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False

    def _generate_html(self, digest_entries: List[Dict], week_of: str) -> str:
        """Generate HTML email content"""
        # Read template
        template_path = os.path.join(
            os.path.dirname(__file__), "..", "templates", "email_template.html"
        )

        try:
            with open(template_path, "r") as f:
                template = f.read()
        except FileNotFoundError:
            logger.warning("Template file not found, using inline template")
            template = self._get_inline_template()

        # Generate article HTML blocks
        articles_html = []

        for i, entry in enumerate(digest_entries, 1):
            article = entry["article"]
            theme = entry["theme"].upper()
            summary = entry["summary"]
            discussion = entry["discussion_prompt"]

            # Theme colors
            theme_colors = {
                "PHILOSOPHY": "#6366f1",
                "PSYCHOLOGY": "#8b5cf6",
                "POLICY": "#3b82f6",
                "CULTURE": "#06b6d4",
                "EDUCATION": "#10b981",
                "FATHERHOOD": "#f59e0b",
                "RELATIONSHIPS": "#ef4444",
            }

            theme_color = theme_colors.get(theme, "#6366f1")

            article_html = f"""
            <div style="margin-bottom: 40px; padding-bottom: 30px; border-bottom: 1px solid #e5e7eb;">
                <div style="display: inline-block; background: {theme_color}; color: white;
                            padding: 4px 12px; border-radius: 4px; font-size: 12px;
                            font-weight: 600; margin-bottom: 12px; text-transform: uppercase;">
                    {theme}
                </div>

                <h2 style="margin: 12px 0; font-size: 22px; font-weight: 600;
                           color: #111827; line-height: 1.4;">
                    <a href="{article.url}" style="color: #111827; text-decoration: none;">
                        {article.title}
                    </a>
                </h2>

                <div style="color: #6b7280; font-size: 14px; margin-bottom: 16px;">
                    {article.source}{' • ' + article.author if article.author else ''}
                    {' • ' + article.published.strftime('%B %d, %Y')}
                </div>

                <p style="color: #374151; font-size: 16px; line-height: 1.7; margin: 16px 0;">
                    {summary}
                </p>

                <div style="background: #f9fafb; border-left: 3px solid {theme_color};
                            padding: 16px; margin: 20px 0;">
                    <div style="color: #6b7280; font-size: 13px; font-weight: 600;
                               margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.5px;">
                        Discussion Prompt
                    </div>
                    <div style="color: #111827; font-size: 15px; line-height: 1.6; font-style: italic;">
                        {discussion}
                    </div>
                </div>

                <a href="{article.url}" style="display: inline-block; color: {theme_color};
                   font-weight: 600; text-decoration: none; font-size: 15px; margin-top: 12px;">
                    Read Full Article →
                </a>
            </div>
            """

            articles_html.append(article_html)

        # Replace placeholders in template
        html = template.replace("{{WEEK_OF}}", week_of)
        html = html.replace("{{ARTICLE_COUNT}}", str(len(digest_entries)))
        html = html.replace("{{ARTICLES}}", "\n".join(articles_html))
        html = html.replace("{{YEAR}}", str(datetime.now().year))

        return html

    def _generate_text(self, digest_entries: List[Dict], week_of: str) -> str:
        """Generate plain text email content"""
        lines = [
            f"WEEKLY MASCULINITY DIGEST - {week_of}",
            "=" * 70,
            "",
            f"This week's digest features {len(digest_entries)} curated articles on masculinity,",
            "male psychology, and gender research.",
            "",
            "=" * 70,
            "",
        ]

        for i, entry in enumerate(digest_entries, 1):
            article = entry["article"]

            lines.extend(
                [
                    f"{i}. {article.title}",
                    f"   [{entry['theme'].upper()}]",
                    f"   {article.source}{' • ' + article.author if article.author else ''}",
                    "",
                    f"   {entry['summary']}",
                    "",
                    f"   Discussion: {entry['discussion_prompt']}",
                    "",
                    f"   Read more: {article.url}",
                    "",
                    "-" * 70,
                    "",
                ]
            )

        lines.extend(
            [
                "",
                "---",
                f"Weekly Masculinity Digest © {datetime.now().year}",
                "Curated with care using Claude AI",
            ]
        )

        return "\n".join(lines)

    def _get_inline_template(self) -> str:
        """Fallback inline HTML template"""
        return """<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Weekly Masculinity Digest</title>
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background-color: #f3f4f6;">
    <div style="max-width: 680px; margin: 0 auto; background-color: #ffffff;">
        <!-- Header -->
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 48px 40px; text-align: center;">
            <h1 style="margin: 0; color: #ffffff; font-size: 32px; font-weight: 700; letter-spacing: -0.5px;">
                Weekly Masculinity Digest
            </h1>
            <p style="margin: 12px 0 0 0; color: #e5e7eb; font-size: 16px;">
                {{WEEK_OF}}
            </p>
        </div>

        <!-- Content -->
        <div style="padding: 40px;">
            <p style="color: #6b7280; font-size: 16px; line-height: 1.6; margin: 0 0 32px 0;">
                This week's digest features <strong>{{ARTICLE_COUNT}} curated articles</strong> on masculinity,
                male psychology, and gender research—selected for intellectual rigor and relevance.
            </p>

            {{ARTICLES}}
        </div>

        <!-- Footer -->
        <div style="background-color: #f9fafb; padding: 32px 40px; text-align: center; border-top: 1px solid #e5e7eb;">
            <p style="margin: 0; color: #9ca3af; font-size: 14px;">
                Weekly Masculinity Digest © {{YEAR}}<br>
                Curated with care using Claude AI
            </p>
        </div>
    </div>
</body>
</html>"""


def main():
    """Test email sender"""
    from config import Config

    if not Config.validate():
        return

    # Create test digest entry
    class MockArticle:
        title = "The Crisis of Male Identity in Modern Society"
        url = "https://example.com/article"
        source = "Test Journal"
        author = "Dr. John Smith"
        published = datetime.now()

    test_entries = [
        {
            "article": MockArticle(),
            "summary": "This article examines the evolving nature of masculine identity in contemporary culture, drawing on recent psychological research and sociological data. The author argues that traditional frameworks are insufficient for understanding modern male experience.",
            "discussion_prompt": "How do you see traditional and modern conceptions of masculinity intersecting in your own life?",
            "theme": "psychology",
        }
    ]

    sender = EmailSender(Config.RESEND_API_KEY, Config.FROM_EMAIL)

    print("Sending test email...")
    success = sender.send_digest(Config.TO_EMAIL, test_entries)

    if success:
        print("✓ Email sent successfully!")
    else:
        print("✗ Email failed to send")


if __name__ == "__main__":
    main()
